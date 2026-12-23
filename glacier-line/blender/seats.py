"""seats, armrests and tables of the panorama coach. every cushion is a part of its own with a rounded edge, so the seams between them are real grooves with piping in them.
seats that stand back to back share one upright shell and do not cut through each other"""
from mats import *
from geo import *
from skin import spl
FL=1.02
sg=lambda c,e:np.sign(c)*np.abs(c)**e
def pad(K,m,F,cx,cz,a,b,p,front,rear,r,nu=60,inner=5,rings=()):
    """cushion on the plane F=(origin,ex,ez,n): outline a rounded rectangle with half sizes a,b round (cx,cz), front(x,z) its height over the plane, rear where it ends, r how far the edge is rounded"""
    o,ex,ez,n=[np.asarray(q,float) for q in F]; u=np.linspace(0,2*np.pi,nu,endpoint=False)+.5*2*np.pi/nu; c,s=sg(np.cos(u),2/p),sg(np.sin(u),2/p); w=min(a,b); e=np.array([0,.035,.13,.29,.50,.75,1.])*r; t=np.r_[1-e/w,np.linspace(1-r/w,0,inner+1)[1:]]; t=np.sort(np.r_[t,np.asarray(rings,float)])[::-1]; R=[]
    for i,q in enumerate(t):
        x,z=cx+a*q*c,cz+b*q*s; d=np.clip(1-(1-q)*w/r,0,1); h=front(x,z)-r*(1-np.sqrt(np.clip(1-d*d,0,1)))
        if i==0: R.append((x,z,np.minimum(np.full(nu,rear),h)))
        R.append((x,z,h))
    V=np.stack([np.stack(q,-1) for q in R]); V=o+V[...,:1]*ex+V[...,1:2]*ez+V[...,2:]*n; k,j=len(R),np.arange(nu); Q=np.concatenate([np.stack([i*nu+j,i*nu+(j+1)%nu,(i+1)*nu+(j+1)%nu,(i+1)*nu+j],1) for i in range(k-1)]); K.add(V.reshape(-1,3),Q if np.dot(np.cross(ex,ez),n)>0 else Q[:,::-1],m)
def slab(K,mt,me,poly,F,h0,h1,r,steps=4):
    """flat board with a softened edge: poly its outline (against the clock), h0..h1 its thickness"""
    from skin import poly2d
    o,e1,e2,n=[np.asarray(q,float) for q in F]; P=np.asarray(poly,float); t=np.roll(P,-1,0)-P; t/=np.linalg.norm(t,axis=1,keepdims=True); g=np.stack([t[:,1],-t[:,0]],1); q=g+np.roll(g,1,0); q/=np.linalg.norm(q,axis=1,keepdims=True); q/=np.clip((q*g).sum(1,keepdims=True),.4,1); A=np.linspace(0,np.pi/2,steps+1); rows=[(r*(1-np.sin(x)),h0+r*(1-np.cos(x))) for x in A]+[(r*(1-np.cos(x)),h1-r*(1-np.sin(x))) for x in A]; N=len(P)
    at=lambda Q,h:o+Q[:,:1]*e1+Q[:,1:2]*e2+h*n; V=np.concatenate([at(P-q*i,h) for i,h in rows]); j=np.arange(N); Q=np.concatenate([np.stack([i*N+j,i*N+(j+1)%N,(i+1)*N+(j+1)%N,(i+1)*N+j],1) for i in range(len(rows)-1)]); right=np.dot(np.cross(e1,e2),n)>0; K.add(V,Q if right else Q[:,::-1],me)
    v,f=poly2d(P-q*r); f=np.asarray(f); K.add(at(v,h1),f if right else f[:,::-1],mt); K.add(at(v,h0),f[:,::-1] if right else f,me)
def rounded(a,b,r,n=7):
    """rounded rectangle against the clock, half sizes a,b"""
    P=[]
    for cx,cy,w in((a-r,b-r,0),(-a+r,b-r,1),(-a+r,-b+r,2),(a-r,-b+r,3)): t=np.linspace(0,np.pi/2,n)+w*np.pi/2; P+=[(cx+r*np.cos(x),cy+r*np.sin(x)) for x in t]
    return np.array(P)
def smooth(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def lean(z): return -.120-.125*(z-.48)                                                 # where the back of a person rests, height by height
def seat(K,mi,x,y,f,number):
    """f=+1 looks towards +Y. x>0: lake side. the aisle seat (|x| small) gets a side cover, a grab handle and its number"""
    M=np.array([1.,f,1.]); O=np.array([x,y,FL]); FB=(O,(1,0,0),(0,0,1),(0,f,0)); FS=(O,(1,0,0),(0,f,0),(0,0,1)); aisle=abs(x)<.7; s=-np.sign(x)
    pil=lambda x_,z_,cx,cz,a,b,h:h*np.clip(1-((x_-cx)/a)**2,0,1)*np.clip(1-((z_-cz)/b)**2,0,1)
    # back: lumbar and upper cushion, side bolsters, head cushion in three parts
    pad(K,mi('fabric'),FB,0,.645,.1475,.1745,9,lambda a,b:lean(b)+pil(a,b,0,.645,.1475,.1745,.008),-.236,.015); pad(K,mi('fabric'),FB,0,.9365,.1475,.1145,9,lambda a,b:lean(b)+pil(a,b,0,.9365,.1475,.1145,.006),-.240,.015)
    bol=lambda b:.008+.024*smooth(1.03,.72,b)*smooth(.44,.56,b)
    for q in(-1,1): pad(K,mi('side'),FB,q*.1925,.755,.0435,.298,7,lambda a,b:lean(b)+bol(b),-.240,.017,nu=56,inner=4)
    pad(K,mi('leather'),FB,0,1.166,.0915,.108,6,lambda a,b:-.197+pil(a,b,0,1.166,.0915,.108,.007),-.2525,.019)
    for q in(-1,1): pad(K,mi('leather'),FB,q*.1375,1.164,.0445,.105,5,lambda a,b,q=q:-.197+.016*smooth(.094,.182,q*a),-.2525,.019,nu=52,inner=4)
    rear(K,mi,x,y,f)
    # sitting part
    pad(K,mi('fabric'),FS,0,.075,.1500,.205,9,lambda a,b:.476-.007*np.exp(-((b+.01)/.10)**2)+.004*smooth(.15,.27,b),.352,.030); 
    for q in(-1,1): pad(K,mi('side'),FS,q*.1945,.075,.0425,.203,7,lambda a,b:np.full_like(a,.487),.352,.020,nu=56,inner=4)
    pad(K,mi('shell'),(O,(1,0,0),(0,f,0),(0,0,-1)),0,.035,.236,.232,9,lambda a,b:np.full_like(a,-.296),-.360,.022,nu=64,inner=2)
    # piping in the grooves
    c8=np.linspace(0,2*np.pi,8,endpoint=False); ring=[(.0031*np.cos(w),.0031*np.sin(w)) for w in c8]
    def cord(P,m='leather'): P=np.asarray(P,float)*M+O; T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); a=np.cross(T,[0,f,0] if abs(T[len(T)//2][1])<.8 else [0,0,1.]); a/=np.linalg.norm(a,axis=1,keepdims=True); K.sweep(ring,[(p_,a1,np.cross(t1,a1)) for p_,a1,t1 in zip(P,a,T)],m=mi(m))
    z=np.linspace(.478,1.046,26); y1=np.linspace(-.125,.262,16)
    for q in(-1,1): cord(np.stack([np.full(26,q*.1487),lean(z)-.0062,z],1)); cord(np.stack([np.full(16,q*.1512),y1,np.full(16,.4665)],1))
    a=np.linspace(-.143,.143,14); cord(np.stack([a,lean(np.full(14,.8203))-.0062,np.full(14,.8203)],1))
    if not aisle: return
    # cover on the aisle side, a softened board
    L=np.array([(-.2546,.285),(.236,.300),(.262,.318),(.270,.350),(.255,.383),(.222,.400),(-.020,.418),(-.075,.440),(-.106,.490),(-.128,.62),(-.150,.82),(-.176,1.02),(-.196,1.13),(-.214,1.185),(-.2546,1.205)]); L=np.stack([L[:,0]*f,L[:,1]],1); L=L if f>0 else L[::-1]
    slab(K,mi('shell'),mi('shell'),L if s>0 else L,((x+s*.2425,y,FL),(0,1,0),(0,0,1),(1,0,0)),*((0.,.009) if s>0 else (-.009,0.)),.0028,3)
    if f>0: P=spl([(x+s*.168,y-.2546,FL+1.262),(x+s*.215,y-.2546,FL+1.288),(x+s*.254,y-.2546,FL+1.272),(x+s*.272,y-.2546,FL+1.222),(x+s*.271,y-.2546,FL+1.12),(x+s*.252,y-.2546,FL+1.066)],34); K.tube(P,.0108,14,mi('alu'))
    from skin import text2d,BOLD
    v,q,w=text2d(str(number),.0150,BOLD,1.,res=3); X=x+s*(.2425+.009); yc,zc=y-f*.2215,FL+1.055; k=lambda a,b,o:np.stack([np.full(len(np.atleast_1d(a)),X+s*o),yc+s*np.atleast_1d(a),zc+np.atleast_1d(b)],1)
    P=rounded(.0185,.0120,.003,4); slab(K,mi('lettering'),mi('lettering'),P if s>0 else P*[1,1],((X,yc,zc),(0,s,0),(0,0,1),(s,0,0)),-.001,.0016,.0005,2); K.add(k(v[:,0]-w/2,v[:,1]-.0052,.0020),q,mi('black'))
def rear(K,mi,x,y,f):
    """moulded shell seen from the seat behind: a field set back by three millimetres, a net with the folder of the line, a coat hook"""
    from skin import text2d,BOLD
    O=np.array([x,y,FL]); F=(O,(1,0,0),(0,0,1),(0,-f,0)); A,B,Z=.2415,.487,.757; q=lambda a,b,p=9.:(np.abs(a/A)**p+np.abs((b-Z)/B)**p)**(1/p)
    pad(K,mi('shell'),F,0,Z,A,B,14,lambda a,b:.2546-.0032*smooth(.872,.858,q(a,b)),.236,.007,nu=112,inner=2,rings=[.90,.884,.876,.872,.868,.864,.860,.856,.848])
    if abs(y-f*.2546)<6.3: return                                                       # two seats stand back to back here, nobody sees this side
    at=lambda a,b,h:np.stack(np.broadcast_arrays(x+np.asarray(a,float),y-f*(.2514+np.asarray(h,float)),FL+np.asarray(b,float)),-1)
    c6=np.linspace(0,2*np.pi,6,endpoint=False)
    def line(P,r,m,n=6): K.tube(np.asarray(P),r,n,m=mi(m))
    # net: a hem at the top, cords crossing below, held by four studs
    w,z0,z1=.158,.470,.690; hang=lambda a,b:(.0035+.019*(1-(a/w)**2)*smooth(z0,z0+.06,b)*(1-.25*smooth(z1-.03,z1,b))); top=lambda a:z1-.010*(1-(a/w)**2)
    t=np.linspace(-w,w,30); line(at(t,top(t),hang(t,top(t))),.0034,'rubber',8); line(at(t,np.full(30,z0),np.full(30,.0035)),.0026,'rubber',8)
    for sd in(-1,1): u=np.linspace(z0,z1,18); line(at(np.full(18,sd*w),u,hang(np.full(18,sd*w),u)),.0026,'rubber',8)
    st=.0232; H=z1-z0
    for k in range(-14,15):
        for sd in(-1,1):
            u=np.linspace(0,1,26); a=k*st+sd*(u-.5)*H*.62; b=z0+u*H; ok=(np.abs(a)<w)&(b<top(a)); 
            if ok.sum()>3: line(at(a[ok],b[ok],hang(a[ok],b[ok])+(.0004 if sd>0 else -.0004)),.00072,'rubber',4)
    for a,b in((-w,z0),(w,z0),(-w,z1),(w,z1)): K.lathe(at(a,b,-.001),(0,-f,0),[(0,.0078),(.0036,.0078),(.0052,.0060),(.0056,.0)],16,mi('chrome'))
    # folder in the net, leaning a little
    g=np.random.default_rng(int(abs(x*1000)+abs(y*37)+(3 if f>0 else 0))); 
    if g.random()<.72:
        r_=g.uniform(-.045,.045); e1=np.array([np.cos(r_),0,np.sin(r_)]); e2=np.array([-np.sin(r_),0,np.cos(r_)]); o=at(g.uniform(-.045,.045),.610,.0052); d=np.array([0,-f,0.]); sx=1 if f>0 else -1; e1=e1*(1 if f>0 else -1)
        P=np.array([(-.052,-.105),(.052,-.105),(.052,.105),(-.052,.105)]); slab(K,mi('red'),mi('lettering'),P,(o,e1,e2,d),0.,.0022,.0004,1)
        v,qq,ww=text2d('GLACIER LINE',.0086,BOLD,1.,res=3); K.add(o+(v[:,:1]-ww/2)*e1+(v[:,1:2]+.078)*e2+.0025*d,qq,mi('lettering')); 
        M_=np.array([(-.052,.010),(-.030,.034),(-.018,.022),(.004,.052),(.020,.030),(.030,.038),(.052,.012),(.052,-.004),(-.052,-.004)])[::-1]; from skin import poly2d; vv,ff=poly2d(M_); K.add(o+vv[:,:1]*e1+vv[:,1:2]*e2+.0026*d,ff,mi('lettering'))
    # hook
    P=at(np.zeros(5)+.150,np.array([1.118,1.116,1.098,1.086,1.094]),np.array([.001,.012,.018,.026,.036])); K.tube(spl(P,16),np.linspace(.0042,.0030,16),10,mi('chrome')); K.lathe(at(.150,1.118,0.),(0,-f,0),[(0,.0115),(.0030,.0115),(.0042,.0098),(.0046,0)],22,mi('chrome'))
def legs(K,mi,sx,y,f):
    """two tubes under each pair of seats, held by the wall and one plate leg near the aisle"""
    for a in(-.120,.125): K.cyl((sx*.300,y+f*a,FL+.262),(sx*1.262,y+f*a,FL+.262),.0165,16,m=mi('alu')); [K.lathe((sx*.300,y+f*a,FL+.262),(-sx,0,0),[(0,.0165),(.003,.0165),(.005,.0120),(.005,0)],16,mi('rubber'))]
    L=np.array([(-.165,.006),(.165,.006),(.165,.018),(.080,.060),(.060,.120),(.145,.240),(.150,.290),(-.150,.290),(-.145,.240),(-.060,.120),(-.080,.060),(-.165,.018)]); slab(K,mi('alu'),mi('alu'),L,((sx*.430,y,FL),(0,1,0),(0,0,1),(1,0,0)),-.007,.007,.002,2)
    slab(K,mi('alu'),mi('alu'),rounded(.034,.185,.012,5),((sx*.430,y,FL),(1,0,0),(0,1,0),(0,0,1)),0.,.008,.0025,2); [K.lathe((sx*.430,y+q*.150,FL+.008),(0,0,1),[(0,.0085),(.0042,.0085),(.0055,.0070),(.0055,0)],6,mi('chrome')) for q in(-1,1)]
def arm(K,mi,x,y,f):
    """armrest: soft pad on a slim carrier that folds up round a pivot"""
    O=np.array([x,y,FL]); pad(K,mi('leather'),(O,(1,0,0),(0,f,0),(0,0,1)),0,.045,.0235,.168,5,lambda a,b:.6225+.002*np.cos(a/.0235*1.5),.594,.0125,nu=48,inner=2)
    L=np.array([(-.150,.545),(-.128,.532),(-.060,.548),(.150,.583),(.200,.592),(.200,.600),(-.140,.600),(-.156,.585)]); L=np.stack([L[:,0]*f,L[:,1]],1); L=L if f>0 else L[::-1]; slab(K,mi('shell'),mi('shell'),L,((x,y,FL),(0,1,0),(0,0,1),(1,0,0)),-.0125,.0125,.003,3)
    for s in(-1,1): K.lathe((x+s*.0120,y-f*.122,FL+.566),(s,0,0),[(0,.026),(.0030,.026),(.0042,.0245),(.0042,.0)],26,mi('shell'))
def table(K,mi,x,y):
    """table for four: thin laminate board with a dark edge on one leg at the wall"""
    slab(K,mi('wood'),mi('edge'),rounded(.45,.25,.050,9),((x,y,FL+.725),(1,0,0),(0,1,0),(0,0,1)),-.013,.013,.0035,4)
    sx=np.sign(x); slab(K,mi('alu'),mi('alu'),rounded(.34,.030,.012,5),((x+sx*.03,y,FL+.704),(1,0,0),(0,1,0),(0,0,1)),-.008,.008,.002,2)
    K.cyl((sx*1.045,y,FL+.01),(sx*1.045,y,FL+.700),.0215,28,m=mi('alu')); K.lathe((sx*1.045,y,FL),(0,0,1),[(0,.088),(.004,.088),(.008,.080),(.012,.050),(.022,.026),(.030,.0216)],40,mi('alu'))
# ---------------------------------------------------------------- materials
def moquette():
    """woven plush as on trains: dark blue grey with a small repeated pattern, 8 dots of the picture on a millimetre"""
    import cv2
    p,q=ROOT+'assets/moquette.png',ROOT+'assets/moquette_h.png'
    if os.path.exists(p) and os.path.exists(q): return p,q
    g=np.random.default_rng(4); S=1024; u=8.; yy,xx=np.mgrid[:S,:S]/u; W=S/u; per=16.; n=lambda s,k:(lambda a:(a-a.mean())/a.std())(np.real(np.fft.ifft2(np.fft.fft2(g.normal(0,1,(S,S)))*np.exp(-((np.fft.fftfreq(S)[:,None]**2+np.fft.fftfreq(S)[None]**2)*(2*np.pi*s*k)**2)/2))))          # seamless noise
    jx,jy=xx+n(.35,u)*.13,yy+n(.35,u)*.13; d=lambda cx,cy:np.hypot((jx-cx+per/2)%per-per/2,(jy-cy+per/2)%per-per/2); b=lambda cx,cy,w,h:np.maximum(np.abs((jx-cx+per/2)%per-per/2)/w,np.abs((jy-cy+per/2)%per-per/2)/h)
    C=np.empty((S,S,3)); C[:]=(40,46,64); C[((jx+jy)%4.)<.9]=(48,55,76)
    for m,c in((d(0,0)<1.35,(150,48,44)),(d(8,8)<1.15,(150,158,172)),(b(8,0,2.3,.55)<1,(92,102,126)),(b(0,8,.55,2.3)<1,(92,102,126))): C[m]=c
    pile=n(.16,u); loops=np.sin(xx*2*np.pi/1.0)*np.sin(yy*2*np.pi/1.0); C*=(1+.13*pile+.07*loops)[...,None]; h=np.clip(.5+.17*pile+.13*loops,0,1); C=cv2.GaussianBlur(np.concatenate([np.concatenate([C]*3,1)]*3,0).astype(np.float32),(0,0),.8)[S:2*S,S:2*S]; cv2.imwrite(p,np.clip(C[...,::-1],0,255).astype(np.uint8)); cv2.imwrite(q,(h*255).astype(np.uint8)); return p,q
def moq_mat(name):
    p,q=moquette(); m,t=material(name); P=OBJ(t); v=t('Mapping',{0:P,3:(1/.128,)*3})
    def im(f,data): i=t('TexImage',{0:v}); i.image=bpy.data.images.load(f,check_existing=True); i.projection='BOX'; i.projection_blend=.12; i.interpolation='Cubic'; (setattr(i.image.colorspace_settings,'name','Non-Color') if data else None); return i.outputs[0]
    w=t.ramp(noise(t,P,5.,5.,.6),[(.30,.80),(.75,1.12)]); c=t.mix(1,im(p,False),w,'MULTIPLY'); c=t.mix(t.math('MULTIPLY',t.ramp(noise(t,P,38.,4.,.6),[(.50,0),(.80,1)]),.12),c,(.10,.105,.12)); lw=t('LayerWeight',{0:.35}).outputs[1]          # plush is lighter where you look along it
    t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':.92,'Specular IOR Level':.18,'Sheen Weight':.32,'Sheen Roughness':.42,'Sheen Tint':(.62,.68,.85,1),'Normal':t('Bump',{'Height':t.math('ADD',t.math('MULTIPLY',im(q,True),.16),noise(t,P,24.,3.,.5)),'Strength':.42,'Distance':.0042})})); return m
def side_mat(name):
    """plain cloth of the bolsters"""
    m,t=material(name); P=OBJ(t); w=t('TexWave',{'Vector':P,'Scale':150.}); w.bands_direction='Z'; w2=t('TexWave',{'Vector':P,'Scale':150.}); w2.bands_direction='X'; a=noise(t,P,6.,5.,.6); c=t.mix(t.ramp(a,[(.3,0),(.75,1)]),(.0125,.0155,.0260),(.0205,.0250,.0400)); c=t.mix(t.math('MULTIPLY',t.math('ADD',w.outputs[1],w2.outputs[1]),.10),c,(.05,.058,.085)); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':.88,'Specular IOR Level':.22,'Sheen Weight':.22,'Sheen Roughness':.4,'Normal':t('Bump',{'Height':t.math('ADD',t.math('MULTIPLY',t.math('ADD',w.outputs[1],w2.outputs[1]),.05),noise(t,P,26.,3.,.5)),'Strength':.40,'Distance':.004})})); return m
def leather_mat(name,col=(.150,.021,.017)):
    """real leather: grain, soft folds from use, shine that changes with wear"""
    m,t=material(name); P=OBJ(t); f1=noise(t,t('Mapping',{0:P,3:(1.,1.,2.6)}),13.,4.,.55); f2=noise(t,t('Mapping',{0:P,3:(1.,1.,1.8)}),46.,5.,.62); cr=t.math('POWER',t.math('SUBTRACT',1.,t.math('ABSOLUTE',t.math('MULTIPLY',t.math('SUBTRACT',f2,.5),5.),clamp=True),clamp=True),3.); v=t('TexVoronoi',{'Vector':P,'Scale':620.}); v.feature='DISTANCE_TO_EDGE'; gr=t.ramp(v.outputs[0],[(.0,0),(.16,1)])
    a=noise(t,P,7.,5.,.6); c=t.mix(t.ramp(a,[(.3,0),(.75,1)]),tuple(x*.72 for x in col),tuple(x*1.32 for x in col)); c=t.mix(t.math('MULTIPLY',cr,.35),c,tuple(x*.42 for x in col)); c=t.mix(t.math('MULTIPLY',t.math('SUBTRACT',1.,gr),.30),c,tuple(x*.45 for x in col)); wear=t.ramp(noise(t,P,17.,5.,.62),[(.45,0),(.75,1)]); r=t.math('ADD',.47,t.math('MULTIPLY',wear,.17)); h=t.math('ADD',t.math('ADD',t.math('MULTIPLY',gr,.030),t.math('MULTIPLY',f1,.42)),t.math('MULTIPLY',cr,-.09))
    t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':r,'Specular IOR Level':.42,'Normal':t('Bump',{'Height':h,'Strength':.55,'Distance':.0060})})); return m
def wood_mat(name,tx):
    m,t=material(name); P=OBJ(t); c=tex(t,tx,'diff',t('Mapping',{0:P,2:(0,0,np.pi/2)}),1.25,True,.05); c=t('HueSaturation',{'Saturation':.95,'Value':1.12,'Color':c}).outputs[0]; s=t.ramp(noise(t,P,9.,6.,.65),[(.45,0),(.72,1)]); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':t.math('ADD',.24,t.math('MULTIPLY',s,.16)),'Specular IOR Level':.5,'Coat Weight':.25,'Coat Roughness':.18})); return m
