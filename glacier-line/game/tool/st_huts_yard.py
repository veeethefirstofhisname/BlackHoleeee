"""the boat yard: an open shed, a rowing boat that is half built, a slip with rails and a winch, planks that dry, the blue of all the boats of this lake"""
from st_huts_kit import *
asp=lambda n:(lambda q:(q[2]-q[0])/(q[3]-q[1]))(cards(n))
def hull(K,L=4.7,B=1.52,H=.56,done=(5,3),st=7):
    """a clinker boat on its keel, bow to +y: frames, moulds, the first planks. z = 0 under the keel"""
    g=house.g; n=61; y=np.linspace(-L/2,L/2,n); u=1-(y+L/2)/L; hb=B/2*np.where(u<.55,1-(1-np.minimum(u/.55,1))**2.1,1-.24*(np.maximum(u-.55,0)/.45)**1.8); hb=np.maximum(hb,.022); sheer=H+.24*(1-u)**2.6+.08*u**2.5; keel=.075+.22*(np.maximum(.12-u,0)/.12)**1.7; pr=np.array([(0.,0.),(.42,.03),(.68,.12),(.84,.28),(.94,.50),(.985,.75),(1.,1.)]); sec=lambda i,sd,k=1.:np.array([(sd*hb[i]*a*k,y[i],keel[i]+(sheer[i]-keel[i])*b) for a,b in pr]); idx=lambda q:int(np.argmin(abs(y-q)))
    for sd,m in zip((-1,1),done):
        P=np.array([sec(i,sd) for i in range(n)])
        for k in range(m):
            nn=np.cross(np.gradient(P[:,k],axis=0),P[:,k+1]-P[:,k]); nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-9; nn*=np.sign(nn[:,:1]*sd+1e-9); e=(P[:,k+1]-P[:,k])*.07; i1=n if k<m-1 or sd<0 else n-9 if 0 else n; i0=0; lo,hi_=P[:,k]-e+nn*.013,P[:,k+1]+nn*.002; X=np.stack([lo-nn*.011,lo,hi_,hi_-nn*.011,lo-nn*.011],1)[i0:i1]; gr(K,X,'fresh',float(np.clip(g.normal(.5,.22),0,1)),sd>0); 
            for j in (0,len(X)-1): K.add(X[j,:4],[[0,1,2,3]] if (sd>0)==(j==0) else [[3,2,1,0]],'fresh',.6)
            for i in range(3,n-3,2): c=P[i,k]+nn[i]*.0135; K.lathe(c,nn[i],[(0,.0042),(.0012,.0030),(.0016,0)],6,'copper')
    for sd in(-1,1): s_=np.array([sec(i,sd)[-1]+[sd*.012,0,-.012] for i in range(n)]); K.tube(s_,.013,6,m='larch')                                                   # ribbands hold the heads of the frames
    for q in np.arange(-L/2+.28,L/2-.55,.31):
        i=idx(q); p=np.vstack([sec(i,-1,.955)[::-1]+[0,0,.020],sec(i,1,.955)[1:]+[0,0,.020]]); K.tube(spl(p,26),.0125,6,m='larch')
    for q in(-1.35,.05,1.25):                                                          # moulds, screwed to the keel for the time being
        i=idx(q); o=np.vstack([sec(i,-1,.93)[::-1],sec(i,1,.93)[1:]])[:,[0,2]]+[0,.035]; f=Fr((0,y[i]+.03,0),S_); o[:,0]*=1; top_=o[0,1]-.02; O=[tuple(p) for p in o if p[1]<top_-.001]; O=[(O[0][0]-.0,top_)]+O+[(O[-1][0],top_)]; O=np.array(O); O=O[::-1] if ((O[:,0]*np.roll(O[:,1],-1)-np.roll(O[:,0],-1)*O[:,1]).sum()<0) else O; plate(K,f,O,-.009,.009,'paleo',.001); K.box((0,y[i],top_-.03),(2*abs(O[:,0]).max()+.16,.045,.05),None,.004,'larch')
    K.sweep([(-.030,-.075),(.030,-.075),(.034,.012),(-.034,.012)],[(np.array([0,y[i],keel[i]]),np.array([1.,0,0]),np.array([0,0,1.])) for i in range(0,n-3)],m=hi['larch']); a=np.linspace(0,1,14); st_=np.array([(0,L/2-.30+.36*q**.75,keel[idx(L/2-.30)]-.02+(sheer[-1]-keel[idx(L/2-.30)]+.14)*q**1.5) for q in a]); K.sweep([(-.028,-.05),(.028,-.05),(.022,.045),(-.022,.045)],[(p,np.array([1.,0,0]),np.array([0,.75-.6*q if 0 else .85,-.5+.45*q])/np.linalg.norm([0,.85,-.5+.45*q])) for p,q in zip(st_,a)],m=hi['larch'])
    i=0; o=np.vstack([sec(i,-1,1.)[::-1],sec(i,1,1.)[1:]])[:,[0,2]]; f=Fr((0,y[0]-.005,0),S_); o=o if ((o[:,0]*np.roll(o[:,1],-1)-np.roll(o[:,0],-1)*o[:,1]).sum()>0) else o[::-1]; plate(K,f,o,-.012,.016,'fresh',.002)
    return y,hb,sheer,keel,idx,sec
def clamp(K,p,d,s=1.):
    """a screw clamp; d: the way its screw goes"""
    d=np.asarray(d,float); d/=np.linalg.norm(d); w=np.array([0,0,1.]); q=np.asarray(p,float); K.tube(bend(np.array([q-d*.045,q-d*.045+w*.10,q+d*.055+w*.10,q+d*.055]),.02,4),.0075,8,m='iron'); K.cyl(q+d*.02,q+d*.13,.0055,8,m='steel'); K.cyl(q+d*.125-w*.05,q+d*.125+w*.05,.0045,8,m='steel'); K.lathe(q+d*.012,d,[(0,.013),(.010,.013),(.012,0)],12,'steel')
def shed_(c):
    g=house.g; K=HK(); gz=lambda x,y:G('yard',x,y); xm=(YX0+YX1)/2; hx=(YX1-YX0)/2; t=math.tan(YP); zr=YE+hx*t; ys=(YY0+.1,-.4,YY1-.1); S=Fr((xm,YY0,0),S_); W=Fr((YX0,(YY0+YY1)/2,0),W_); hy=(YY1-YY0)/2
    for x in(YX0+.1,YX1-.1):
        for y in ys: z=gz(x,y); boulder(K,(x,y,z+.02),(.25,.23,.22),g,'mossy',n=24,rough=.10); K.box((x,y,(z+.17+YE)/2),(.17,.17,YE-z-.17),None,.014,'oldwood')
        K.box((x,(YY0+YY1)/2,YE-.02),(.17,YY1-YY0+.5,.18),None,.012,'oldwood')
        for y,s in((ys[0],1),(ys[1],1),(ys[1],-1),(ys[2],-1)): p=np.array([x,y+s*.05,YE-.85]); q=np.array([x,y+s*.80,YE-.10]); d=(q-p); L=np.linalg.norm(d); d/=L; K.box((p+q)/2,(.10,.10,L),np.stack([[1.,0,0],np.cross(d,[1.,0,0]),d],1),.008,'oldwood')
    for y in ys: K.box((xm,y,YE-.02),(YX1-YX0+.06,.16,.18),None,.012,'oldwood'); K.box((xm,y,(YE+zr)/2),(.14,.14,zr-YE),None,.010,'oldwood')
    boards(K,S,-hx-.03,hx+.03,.95,lambda u:zr-abs(u)*t-.03,[(-.95,-.05,2.05,2.75)],'oldwood',(.15,.24),.026,0.,True,.006); boards(K,W,-hy-.03,hy*0+.2,.55,lambda u:YE+.05,[],'oldwood',(.15,.24),.026,0.,True,.006) if 0 else boards(K,W,-hy-.03,hy+.03,.55,lambda u:YE+.05,[],'oldwood',(.15,.24),.026,0.,True,.006)
    f=S.at(-.5,0.); window2(K,f,.88,2.06,.66,.001,o=-.02,m='oldwood',rows=2); [bx(K,f,(q*.55,.036,2.40),(.22,.030,.86),.004,'oldwood') for q in(-1,1)]; [bx(K,f,(0,.036,2.40+q*.39),(1.36,.034,.11),.004,'oldwood') for q in(-1,1)]; [bx(K,f,(q*.55,-.03,2.40),(.22,.05,.80),.004,'oldwood') for q in(-1,1)]; [bx(K,f,(0,-.03,2.40+q*.37),(1.32,.05,.12),.004,'oldwood') for q in(-1,1)]; [bx(K,S,(0,-.05,z),(2*hx-.1,.09,.12),.006,'oldwood') for z in(1.15,2.0,2.95)]; [bx(K,W,(0,-.05,z),(2*hy-.1,.09,.12),.006,'oldwood') for z in(.95,2.0)]
    gable(K,xm,YY0-.45,YY1+.75,YE,hx,YP,.55,'shingle',ex=.155,ln=.42,purl=(0.,.5,1.),raf=.85,b=.12,lin='oldwood',beam='oldwood')
    for u,z in((-1.5,0),(-1.2,.03)): 0
    # work bench along the back wall, moulds on the wall, oars under the roof
    x0,x1=-5.1,-2.65; y=YY0+.46; zb=gz(-3.9,y)+.0; zt=zb+.86; K.box(((x0+x1)/2,y,zt-.035),(x1-x0,.66,.07),None,.008,'paleo'); [K.box((x,y+s*.24,(zt+gz(x,y))/2-.08),(.10,.09,zt-gz(x,y)-.02),None,.008,'oldwood') for x in(x0+.2,(x0+x1)/2,x1-.2) for s in(-1,1)]; K.box(((x0+x1)/2,y,zb+.24),(x1-x0-.3,.50,.03),None,.004,'oldwood')
    b=S.at(0,0,0); f=Fr((xm,YY0+.02,0),N_)
    for x,z,q in((-4.75,2.35,1.),(-4.2,2.42,.86),(-3.65,2.38,.7)): a=np.linspace(0,np.pi,15); P=np.stack([.24*q*np.sign(np.cos(a))*np.abs(np.cos(a))**.6,-.30*q*np.sin(a)**.7],1); fm=Fr((x,YY0+.045,z),N_); P=P if ((P[:,0]*np.roll(P[:,1],-1)-np.roll(P[:,0],-1)*P[:,1]).sum()>0) else P[::-1]; plate(K,fm,P,0,.014,'paleo',.001); K.cyl(fm.p(0,.0,-.03),fm.p(0,.03,-.03),.004,8,m='iron')
    for i,x in enumerate((-7.6,-7.35,-7.1)): K.cyl((x,-2.9,YE+.18+.02*i),(x+.05,-.4,YE+.18),.021,10,m='larch'); K.box((x+.055,.0,YE+.18),(.13,.85,.014),rot('o',.2*i),.005,'larch')
    tin=lambda x,y,z,r,h,m,open_=True:(K.lathe((x,y,z),(0,0,1),[(0,0),(0,r),(.004,r*1.02),(h-.006,r*1.02),(h,r*1.05),(h+.004,r),(h-.018,r*.97)]+([(h-.020,0)] if not open_ else []),32,'zinc'),open_ and K.lathe((x,y,z),(0,0,1),[(h-.022,r*.972),(h-.021,0)],32,m),K.lathe((x,y,z),(0,0,1),[(h*.22,r*1.024),(h*.80,r*1.026)],32,'paper'),[K.box((x+r*1.03*math.cos(a),y+r*1.03*math.sin(a),z+h*q),(.004,.012,h*w),rot('z',a),.001,m) for a,q,w in((.4,.86,.25),(1.9,.78,.40),(2.3,.90,.16),(4.4,.8,.36))])
    tin(-2.98,y+.10,zt,.085,.19,'bluew'); tin(-3.20,y-.08,zt,.085,.19,'bluew',False); tin(-3.19,y+.16,zt,.055,.12,'whitew'); tin(-2.95,y-.16,zt,.085,.19,'bluew',False); q=np.array([-2.98,y+.10,zt+.19]); d=np.array([.6,.25,.45]); d/=np.linalg.norm(d); K.lathe(q-d*.05,d,[(0,.0),(0,.014),(.07,.011),(.14,.015),(.20,.017),(.205,0)],14,'larch'); K.box((-3.45,y+.12,zt+.012),(.06,.10,.020),rot('z',.5),.004,'bluew'); K.lathe((-3.45,y+.12,zt+.018),(-.5,-.9,.06),[(.04,.010),(.12,.012),(.20,.016),(.205,0)],12,'larch')
    for _ in range(120):                                                                 # shavings, long curls from the plane
        on_b=g.random()<.22; x=g.uniform(-4.6,-3.6) if on_b else g.normal(YBX,.75); yy=y+g.uniform(-.1,.28) if on_b else g.uniform(-2.7,2.0); z=zt if on_b else gz(x,yy)+.012; r=g.uniform(.008,.017); w=g.uniform(.012,.030); a=np.linspace(0,g.uniform(4,13),26); ax=g.uniform(0,6.28); u=np.array([math.cos(ax),math.sin(ax),0]); v=np.array([-math.sin(ax),math.cos(ax),0]); rr=r*(1-a*.03); C=np.array([x,yy,z+r])+np.outer(rr*np.cos(a),v)+np.outer(rr*np.sin(a),[0,0,1.])+np.outer(a*g.uniform(.0005,.0035),u); gr(K,np.stack([C,C+u*w],1),'fresh',float(g.random()))
    fin(c,'shed',K,40); w=min(2.7,.40*asp('yard')); h=w/asp('yard'); K=HK(); f=S.at(0.,0.); ZS=3.02+h/2; bx(K,f,(0,.045,ZS),(w+.10,.030,h+.10),.004,'whitew'); [bx(K,f,(0,.055,ZS+s*(h/2+.045)),(w+.16,.05,.03),.004,'bluew') for s in(-1,1)]; fin(c,'signboard',K); p=f.p(0,.0615,ZS-h/2); d=f.ux*w; d=d if d[0]>0 else -d; picc(c,'sign','yard',p-d/2,tuple(d),(0,0,h),n=(3,2))
    scan(c,'bench_vice_01',(-4.75,y+.27,zt),turn=0.); scan(c,'hand_plane_no4',(-4.10,y+.10,zt),turn=70.); scan(c,'handsaw_wood',(-3.72,y-.05,zt+.01),turn=200.)
def boat_(c):
    """the boat on its two trestles"""
    g=house.g; K=HK(); z0=max(G('yard',YBX,YBY-1.4),G('yard',YBX,YBY+1.4)); zk=z0+.56; K0=HK(); y,hb,sh,ke,idx,sec=hull(K0); d=np.array([YBX,YBY,zk]); K0.V=[v+d for v in K0.V]; K.V+=K0.V; K.Q+=[q+K.n for q in K0.Q]; K.QM+=K0.QM; K.A+=K0.A; K.T+=K0.T; K.n+=K0.n
    for q in(-1.35,1.25):
        yy=YBY+q; zt=zk; K.box((YBX,yy,zt-.06),(1.35,.12,.12),None,.010,'oldwood')
        for a in(-1,1):
            for b in(-1,1): zg=G('yard',YBX+a*.62,yy+b*.24); p=np.array([YBX+a*.50,yy+b*.03,zt-.11]); r=np.array([YBX+a*.62,yy+b*.24,zg-.02]); v=r-p; L=np.linalg.norm(v); v/=L; w=np.cross(v,[1.,0,0]); w/=np.linalg.norm(w); K.box((p+r)/2,(.075,.050,L),np.stack([np.cross(w,v),w,v],1),.005,'oldwood')
        for s in(-1,1): i=idx(q); k=sec(i,s)[3]+d; p=np.array([YBX+s*.60,yy,zt]); v=k-p+[0,0,-.03]; L=np.linalg.norm(v); v/=L; K.box((p+k)/2,(.045,.045,L),np.stack([[0,1.,0],np.cross(v,[0,1.,0]),v],1),.004,'larch')             # shores
    for s,q in((-1,.9),(-1,-.6),(1,.2),(1,-1.6),(1,1.45)): i=idx(q); k=5 if s<0 else 3; clamp(K,sec(i,s)[k]+d+[0,0,-.02],(s,0,0))
    x,yy=YBX+1.02,YBY+.35; zg=G('yard',x,yy); K.box((x,yy,zg+.23),(.42,.30,.03),None,.005,'paleo'); [K.box((x+a*.15,yy+b*.10,zg+.11),(.045,.045,.24),None,.005,'oldwood') for a in(-1,1) for b in(-1,1)]; q=np.array([x-.02,yy,zg+.245]); K.lathe(q+[0,0,.0],(0,0,1),[(0,0),(0,.045),(.05,.05),(.052,.047),(.006,.043),(.005,0)],24,'tin'); [K.lathe(q+[g.uniform(-.03,.03),g.uniform(-.03,.03),.012],(g.normal(),g.normal(),.4),[(0,.004),(.001,.004),(.0015,.0016),(.028,.0012),(.029,0)],7,'copper') for _ in range(22)]; K.cyl((x+.13,yy-.12,zg+.258),(x+.10,yy+.14,zg+.258),.012,12,m='larch'); K.box((x+.098,yy+.155,zg+.262),(.075,.024,.024),rot('z',.1),.004,'steel')
    fin(c,'boat',K,40)
def slip_(c):
    """rails into the water, a cradle, the winch that pulls it up; planks with laths between them"""
    g=house.g; K=HK(); gz=lambda x,y:G('yard',x,y); y=np.linspace(-2.1,9.4,60); zl=np.array([gz(YR,q) for q in y]); from scipy.ndimage import gaussian_filter1d as g1; zl=g1(zl,3)+.075; zf=lambda q:float(np.interp(q,y,zl))
    for q in np.arange(-2.0,9.3,.72): K.box((YR+g.normal(0,.02),q,zf(q)-.075),(1.55,.20,.15),rot('u',-.13)@rot('z',g.normal(0,.02)),.012,'oldwood')
    for s in(-1,1):
        fr_=[(np.array([YR+s*YG,q,z]),np.array([1.,0,0]),np.array([0,.13,1.])/math.hypot(1,.13)) for q,z in zip(y,zl)]
        for P in([(-.045,0),(.045,0),(.045,.010),(.007,.018),(-.007,.018),(-.045,.010)],[(-.007,.017),(.007,.017),(.007,.062),(-.007,.062)],[(-.024,.060),(.024,.060),(.024,.074),(.016,.082),(-.016,.082),(-.024,.074)]): K.sweep(P,fr_,m=hi['rust'])
    yc=1.35
    for q in(-.62,.62):
        for s in(-1,1): z=zf(yc+q)+.082; K.lathe((YR+s*YG-.030,yc+q,z+.10),(1,0,0),[(0,.10),(.045,.10),(.046,.122),(.060,.122),(.062,0)],28,'rust'); K.lathe((YR+s*YG-.031,yc+q,z+.10),(1,0,0),[(0,.10),(.0005,0)],28,'rust')
        z=zf(yc+q)+.082; K.cyl((YR-YG-.10,yc+q,z+.10),(YR+YG+.10,yc+q,z+.10),.018,12,m='rust'); K.box((YR,yc+q,z+.19),(1.32,.13,.13),None,.010,'oldwood'); [K.box((YR+s*.40,yc+q,z+.36),(.42,.10,.10),rot('o',-s*.55),.010,'oldwood') for s in(-1,1)]; [K.box((YR+s*.40-s*.03,yc+q,z+.415),(.40,.13,.025),rot('o',-s*.55),.008,'canvasg') for s in(-1,1)]
    zc=(zf(yc-.62)+zf(yc+.62))/2+.32; [K.box((YR+s*.34,yc,zc-.0),(.10,1.7,.10),rot('u',-.13),.008,'oldwood') for s in(-1,1)]
    yw=-2.45; zg=gz(YR,yw); K.box((YR,yw,zg+.04),(1.0,.75,.20),None,.02,'conc'); [K.box((YR+s*.30,yw,zg+.46),(.035,.42,.66),None,.006,'hsteel') for s in(-1,1)]; K.lathe((YR-.27,yw,zg+.52),(1,0,0),[(0,.17),(.012,.17),(.014,.085),(.526,.085),(.528,.17),(.54,.17),(.541,0)],32,'rust'); [K.lathe((YR-.24+.021*i,yw,zg+.52),(1,0,0),[(0,.086),(.005,.096),(.0105,.098),(.016,.096),(.021,.086)],28,'steel') for i in range(23)]
    K.lathe((YR+.33,yw,zg+.52),(1,0,0),[(0,.21),(.035,.21),(.036,.17),(.012,.165),(.012,.04),(.05,.04),(.051,0)],44,'hsteel'); K.lathe((YR+.33,yw+.265,zg+.60),(1,0,0),[(0,.062),(.040,.062),(.041,0)],20,'hsteel'); K.cyl((YR+.33,yw+.265,zg+.60),(YR+.47,yw+.265,zg+.60),.014,12,m='steel'); K.box((YR+.475,yw+.265,zg+.76),(.018,.040,.36),None,.004,'hsteel'); K.cyl((YR+.48,yw+.265,zg+.92),(YR+.62,yw+.265,zg+.92),.017,14,m='larch'); K.cyl((YR-.36,yw,zg+.52),(YR+.40,yw,zg+.52),.020,12,m='steel')
    K.tube(np.array([(YR-.05,yw+.09,zg+.50),(YR-.02,yc-1.2,zf(yc-1.2)+.30),(YR,yc-.62,zf(yc-.62)+.25)]),.006,8,m='steel')
    # planks drying in the wind
    x0,y0=YPX,YPY; L=4.3; zt=max(gz(x0+a*L/2,y0+b*.5) for a in(-1,1) for b in(-1,1))+.20
    for a in(-1.75,-.6,.6,1.75): [K.box((x0+a,y0+b*.40,(zt+gz(x0+a,y0+b*.4))/2-.08),(.16,.16,zt-gz(x0+a,y0+b*.4)+.06),None,.012,'oldwood') for b in(-1,1)]; K.box((x0+a,y0,zt-.045),(.11,1.05,.09),None,.008,'oldwood')
    z=zt
    for k in range(9):
        yy=y0-.50
        while yy<y0+.40: w=g.uniform(.15,.24); K.box((x0+g.normal(0,.05),yy+w/2,z+.0125),(L+g.normal(0,.10),w,.025),rot('z',g.normal(0,.003)),.002,('fresh','larch','fresh','paleo')[int(g.integers(0,4))],float(g.random())); yy+=w+.018
        z+=.025; 
        if k<8: [K.box((x0+a,y0,z+.010),(.022,1.0,.020),None,.001,'larch') for a in(-1.75,-.6,.6,1.75)]; z+=.020
    [K.box((x0+u,y0+s*.24,z+.06*0+.012),(1.25,.52,.004),rot('u',-s*.05)@rot('o',g.normal(0,.006)),.001,'zinc') for u in(-1.5,-.35,.85,1.7) for s in(-1,1)]; [boulder(K,(x0+u,y0+.05,z+.06),(.12,.10,.10),g,'mossy',n=14) for u in(-1.7,-.2,1.5)]
    fin(c,'slip',K,40); scan(c,'wooden_bucket_01',(YX1+.35,-2.6,gz(YX1+.35,-2.6)),turn=30.); scan(c,'wooden_ladder_02',(YX1+.2,1.6,gz(YX1+.2,1.6)),turn=10.) if 0 else None
    xs=np.arange(YX0-.5,1.9,.16); ys=np.arange(YY0-.5,7.0,.16); X,Y=np.meshgrid(xs,ys); from scipy.ndimage import gaussian_filter as gf; q=np.maximum(np.maximum(YX0+.1-X,X-(YX1+.9+1.4*np.clip((2.-Y)/3.,0,1)*(Y>-2.6))),np.maximum(YY0-Y,Y-3.4)); d=q+.35*gf(g.normal(0,1,X.shape),3)*3; on_=np.clip((.35-d)/.7,0,1); Z=ground('yard',X,Y)+np.where(d<.6,.012-.03*np.clip((d-.2)/.4,0,1)+.004*gf(g.normal(0,1,X.shape),1.6)*3,np.nan); turf(c,'floor',np.stack([X,Y,Z],-1),mead=1-on_,path=on_*.75,quay=on_*.35)
JOBS=dict(hut_yard_shed=shed_,hut_yard_boat=boat_,hut_yard_slip=slip_)
