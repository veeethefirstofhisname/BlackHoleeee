"""what men have left in the hidden siding: telephone, hooks with helmets, workbench, crates under a cover, rope, a rack; and the corner of somebody who comes here every year: stool, candles, dried flowers, strokes of chalk.
Own axes everywhere: x to the right, y ahead (downhill), z up. Things at the left wall: wall at x = 0, they stand out to +x; things at the right wall: wall at x = 0, they stand out to -x; zero = floor"""
from st_siding_base import *
from geo import Kit
import json
from st_siding_track import right_out,loft,bolt
from st_siding_gate import plate,circle,R3,turn,rivet
Z3=np.array([0,0,1.]); TX='/tmp/claude-0/s/952884577171/scratchpad/b3d/assets/tx/st_siding_'
def bolt_(p,d): K=Kit(); K.lathe(p,d,[(0,.0095),(.0025,.0085),(.004,.004),(.0042,.0003)],14,m=0); return K
def sign(c,name,R,key,O,X,Y,w,mat,h=None,bulge=.006,rim=True):
    """a plate of sheet iron with rounded corners, slightly domed; O: its middle, X along the text, Y up"""
    x0,y0,x1,y1=R[key]; h=h or w*(y1-y0)/(x1-x0); X,Y=np.asarray(X,float),np.asarray(Y,float); N=np.cross(X,Y); s,t=np.meshgrid(np.linspace(0,1,21),np.linspace(0,1,13),indexing='ij'); s,t=s.ravel(),t.ravel(); e=np.minimum(np.minimum(s,1-s)*w,np.minimum(t,1-t)*h); dz=bulge*(1-np.exp(-e/.02))-.004*(e<.001); P=np.asarray(O,float)+X*((s-.5)*w)[:,None]+Y*((t-.5)*h)[:,None]+N*dz[:,None]; f=gridf(21,13); f=f if (normals(P,f)@N).mean()>0 else f[:,::-1]; uv=np.stack([(x0+(x1-x0)*s)/2048,1-(y1-(y1-y0)*t)/2048],1); o=mesh(name,P,f,mat=mat,coll=c,uv=uv); return o
def helmet():
    """a steel helmet of that time: deep bowl, low edge that swings out over ears and neck. Kits: steel, leather"""
    K=Kit(); L=Kit(); nt,nv=72,20; t=np.arange(nt)*2*np.pi/nt; v=np.linspace(0,1,nv); S=[]
    def ring(q,off):
        c=np.cos(t); s=np.sin(t); a=q**.72*np.pi/2*1.02; r=np.sin(np.minimum(a,np.pi/2)); z=np.cos(a)*.150; low=-.045*ss(.72,1,q)*(1+.45*np.abs(c)-.25*np.maximum(s,0)); fl=.030*ss(.80,1,q)*(.55+.75*np.maximum(-s,0)+.55*np.abs(c)+.35*np.maximum(s,0)); return np.stack([(.118+off)*r*c+fl*c,(.142+off)*r*s+fl*s*1.1,z+low+off*np.cos(a)],1)
    X=np.array([ring(q,0.) for q in v]+[ring(1.,-.0022)]+[ring(q,-.0022) for q in v[::-1]]); m=len(X); i=np.arange((m-1)*nt); r,c=divmod(i,nt); K.add(X.reshape(-1,3),np.stack([r*nt+c,r*nt+(c+1)%nt,(r+1)*nt+(c+1)%nt,(r+1)*nt+c],1),0); [rivet(K,ring(.70,.0)[k],ring(.70,1.)[k]-ring(.70,.0)[k],.0045) for k in(0,nt//2,nt//4+3)]
    a,b=ring(.93,-.004)[2],ring(.93,-.004)[nt//2-2]; from skin import spl; q=spl(np.array([a,a+[.004,.0,-.07],(a+b)/2+[0,.01,-.155],b+[-.004,0,-.07],b]),30); T=np.gradient(q,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); w=np.array([0,1.,0]); S=np.stack([q+w*.008,q+w*.008+np.cross(T,w)*.002,q-w*.008+np.cross(T,w)*.002,q-w*.008],1); loft(L,S,0,.4); band=np.array([ring(.86,-.007),ring(.95,-.010)]); L.add(band.reshape(-1,3),np.stack([np.arange(nt),(np.arange(nt)+1)%nt,nt+(np.arange(nt)+1)%nt,nt+np.arange(nt)],1),0,.3); return right_out(K),L
def telephone():
    """a wall telephone of iron and bakelite with a crank, two bells on top. Wall at x = 0, zero in its middle. Kits: iron, bakelite, brass, wire"""
    K,Q,Br,C=Kit(),Kit(),Kit(),Kit(); w,h,d=.19,.27,.125; o=[(-w/2+.02,-h/2),(w/2-.02,-h/2),(w/2,-h/2+.02),(w/2,h/2-.03),(w/2-.03,h/2),(-w/2+.03,h/2),(-w/2,h/2-.03),(-w/2,-h/2+.02)]; S=[]
    for x,e in((.0,0),(.018,0),(.022,-.004),(d-.012,-.007),(d,-.018)): S.append([(x,p[0]*(1+2*e/w),p[1]*(1+2*e/h)) for p in o])
    loft(K,np.array(S),0,0.); K.box((.006,0,0),(.012,w+.05,h+.07),bev=.004,m=0); [bolt(K,(.012,a,b),(1,0,0),.004,.006,0,.007) for a in(-.105,.105) for b in(-.15,.15)]
    for s in(-1,1): Br.lathe((.055,s*.046,h/2+.030),(0,0,1.),[(-.012,.040),(-.010,.0405),(.004,.037),(.014,.027),(.020,.012),(.021,.0004)],36,m=0); K.cyl((.055,s*.046,h/2-.002),(.055,s*.046,h/2+.052),.004,10,m=0)
    K.cyl((d*.55,w/2,-.02),(d*.55,w/2+.030,-.02),.008,14,m=0); K.box((d*.55+.0,w/2+.030,-.045),(.012,.007,.066),bev=.002,m=0,a=.6); Q.lathe((d*.55,w/2+.030,-.072),(0,1.,0),[(0,.0005),(0,.008),(.004,.010),(.030,.012),(.040,.010),(.042,.0005)],20,m=0)
    # cradle and handset, across the box
    [K.tube([(d-.01,s*.045,.085),(d+.030,s*.045,.085),(d+.042,s*.045,.100),(d+.045,s*.045,.118)],.006,10,m=0,a=.4) for s in(-1,1)]; y=np.linspace(-.105,.105,24); z=.112+.018*(1-(y/.105)**2); x=d+.024+0*y; Q.tube(np.stack([x,y,z],1),.0125+.004*np.exp(-((np.abs(y)-.09)/.02)**2),18,m=0)
    for s in(-1,1): n=np.array([-.25,s*.10,-1.]); n/=np.linalg.norm(n); p=np.array([d+.024,s*.100,.112]); Q.lathe(p,n,[(-.010,.0005),(-.008,.016),(0,.022),(.016,.027),(.026,.0285),(.030,.026),(.031,.018),(.028,.0005)],32,m=0)
    from skin import spl; g=np.random.default_rng(5); P=spl(np.array([(d+.02,-.118,.10),(d+.03,-.135,.03),(d+.01,-.13,-.10),(d-.02,-.10,-.20),(.07,-.045,-.22),(.06,-.02,-h/2)]),70); C.tube(P,.0036,8,m=0); K.tube([(.03,.02,-h/2+.01),(.03,.02,-.25),(.03,.02,-.60)],.0105,10,m=0); [K.box((.012,.02,zz),(.024,.045,.012),bev=.002,m=0) for zz in(-.27,-.52)]; return right_out(K),right_out(Q),right_out(Br),right_out(C)
def hook_board():
    """a board with seven iron hooks. Wall at x = 0, zero in the middle of the board. Kits: wood, iron; and the places of the hooks"""
    W,K=Kit(),Kit(); W.box((.014,0,0),(.026,1.62,.135),bev=.004,m=0,a=.5); H=[]
    for y in np.linspace(-.69,.69,7): K.box((.030,y,.005),(.005,.026,.095),bev=.001,m=0); [rivet(K,(.0325,y,z),(1,0,0),.004) for z in(.04,-.03)]; K.tube([(.032,y,.035),(.075,y,.030),(.098,y,.045),(.102,y,.070)],[.0045,.0045,.0042,.004],10,m=0,a=.35); K.tube([(.032,y,-.022),(.052,y,-.034),(.060,y,-.022),(.060,y,-.006)],.0038,10,m=0,a=.35); H.append((.090,y,.036))
    return right_out(W),right_out(K),H
def bag(g):
    """a canvas satchel with its flap, hangs from a strap. zero: the hook. Kits: canvas, leather"""
    K,L=Kit(),Kit(); nu,nv=44,30; u,v=np.meshgrid(np.linspace(0,2*np.pi,nu,endpoint=False),np.linspace(0,1,nv),indexing='ij'); w=.16*(1-.10*v); d=.050*(1+.55*np.sin(np.pi*np.clip(v*.9+.05,0,1))-.35*(1-v)); e=.55; cx=np.sign(np.cos(u))*np.abs(np.cos(u))**e; cy=np.sign(np.sin(u))*np.abs(np.sin(u))**e; end=np.clip(np.minimum(v,1-v)/.05,0,1)**.5; P=np.stack([d*cy*end+.055,w*cx*(.9+.1*end),-.42-.27*v],-1); n=fbm(P[...,0].ravel()*1.5,P[...,1].ravel(),P[...,2].ravel(),scale=.11,oct=4,seed=9).reshape(u.shape)*.014; P[...,0]+=n*np.sign(cy); i=np.arange(nu*(nv-1)); r,c=divmod(i,nv-1); K.add(P.reshape(-1,3),np.stack([r*nv+c,((r+1)%nu)*nv+c,((r+1)%nu)*nv+c+1,r*nv+c+1],1),0,.5)
    y=np.linspace(-.150,.150,16); z=np.linspace(0,1,14); Y,Zz=np.meshgrid(y,z,indexing='ij'); X=.055+.062+.028*np.sin(np.pi*np.clip(Zz*.7+.2,0,1))+.004*np.sin(Y*40+Zz*3); X=np.where(Zz<.12,.055+(X-.055)*(Zz/.12)**.5,X); K.grid(np.stack([X,Y*(1-.04*Zz),-.415-.185*Zz],-1),0,.5+0*X); K.grid(np.stack([X-.004,Y*(1-.04*Zz),-.415-.185*Zz],-1),0,.5+0*X,flip=True); [L.box((.055+.092,s*.075,-.60),(.006,.024,.13),bev=.002,m=0,a=.3) for s in(-1,1)]
    from skin import spl; P=spl(np.array([(.05,-.15,-.43),(.02,-.10,-.20),(.0,-.012,.0),(.0,.012,.0),(.02,.10,-.20),(.05,.15,-.43)]),46); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); X_=np.array([1.,0,0]); loft(L,np.stack([P+X_*.014,P+X_*.014+np.cross(T,X_)*.003,P-X_*.014+np.cross(T,X_)*.003,P-X_*.014],1),0,.4); return K,L
def rope(turns=6,R=.17,r=.0085,seed=4):
    """a coil of rope that hangs from a hook at zero"""
    from skin import spl; g=np.random.default_rng(seed); n=turns*30; a=np.linspace(0,turns*2*np.pi,n); rr=R+.012*np.sin(a*.37)+g.normal(0,.004,turns+2)[(a/(2*np.pi)).astype(int)]; P=np.stack([.018*np.sin(a*.21+1)+.010*np.sin(a*1.3)+np.linspace(-.02,.02,n),rr*np.sin(a)*.72,-rr*1.25+rr*np.cos(a)*1.25-.004*np.cos(a*3)],1); K=Kit(); K.tube(P,r,10,m=0); b=np.linspace(0,4.2*2*np.pi,130); y0=R*.70; K.tube(np.concatenate([np.stack([.050*np.cos(b),y0+.036*np.sin(b),-R*1.20+np.linspace(.042,-.036,130)+.004*np.sin(b*.7)],1),spl(np.array([(.050*np.cos(b[-1]),y0+.036*np.sin(b[-1]),-R*1.20-.036),(.060,y0+.020,-R*1.20-.055),(.052,y0+.034,-R*1.20-.11),(.047,y0+.026,-R*1.20-.19)]),14)[1:]]),r,10,m=0); return right_out(K)
def bench():
    """a heavy bench of planks at the right wall, two metres long. Kits: wood, iron"""
    K,I=Kit(),Kit(); g=np.random.default_rng(7)
    for i in range(4): K.box((-.62+.16*i-.003,g.normal(0,.006),.845+g.normal(0,.0012)),(.155,2.04+g.normal(0,.01),.055),bev=.004,m=0,a=g.random())
    for y in(-.86,.86):
        for x in(-.60,-.10): K.box((x,y,.41),(.09,.09,.815),bev=.005,m=0,a=g.random())
        K.box((-.35,y,.765),(.56,.055,.105),bev=.004,m=0,a=g.random()); K.box((-.35,y,.17),(.56,.045,.09),bev=.004,m=0,a=g.random())
        for x in(-.60,-.10): bolt(I,(x-.0,y+math.copysign(.045,y),.765),(0,math.copysign(1,y),0),.006,.016,0,.012)
    for i in range(3): K.box((-.54+.17*i,0,.235),(.16,1.86,.025),bev=.003,m=0,a=g.random())
    K.box((-.655,0,.760),(.028,1.80,.11),bev=.003,m=0,a=.4); K.box((-.02,0,1.02),(.026,1.95,.30),bev=.003,m=0,a=.3); [I.box((-.045,y,1.10),(.03,.004,.05),bev=.001,m=0) for y in np.linspace(-.8,.8,9)]; [I.tube([(-.034,y,1.10),(-.085,y,1.095),(-.095,y,1.115)],.004,8,m=0) for y in np.linspace(-.85,.85,8)]; return K,right_out(I)
def shelf():
    K,I=Kit(),Kit(); K.box((-.13,0,0),(.25,1.55,.028),bev=.003,m=0,a=.6)
    for y in(-.60,.60): I.box((-.006,y,-.12),(.010,.035,.24),bev=.002,m=0); I.box((-.11,y,-.018),(.22,.035,.006),bev=.001,m=0); I.box((-.10,y,-.12),(.006,.030,.29),turn((0,1,0),45),bev=.001,m=0)
    return K,right_out(I)
def cover(boxes,x0,x1,y0,y1,drop,seed=3,st=.028):
    """a canvas thrown over boxes (x0,y0,x1,y1,height): it lies on them, sags between them and falls down at the sides"""
    from scipy.ndimage import gaussian_filter; X,Y=np.meshgrid(np.arange(x0,x1,st),np.arange(y0,y1,st),indexing='ij'); H=np.zeros(X.shape)
    for a,b,c,d,h in boxes: q=np.maximum(np.maximum(a-X,X-c),np.maximum(b-Y,Y-d)); H=np.maximum(H,h-np.clip(q-.012,0,9)*drop)
    H=np.maximum(gaussian_filter(H,1.1),0.02); f1=fbm(X.ravel(),Y.ravel(),0.,scale=.30,oct=4,seed=seed).reshape(X.shape); f2=ridged(X.ravel()*1.,Y.ravel()*.55,0.,scale=.26,oct=3,seed=seed+1).reshape(X.shape); sl=np.hypot(*np.gradient(H,st)); H=H+np.clip(sl/3,0,1)*(f2-.4)*.05+f1*.018+.006; return np.stack([X,Y,H],-1)
def candle(h,g,r=.0125):
    """a stub of a candle with wax that ran down"""
    K=Kit(); t=np.arange(20)*2*np.pi/20; v=np.linspace(0,1,8); S=[]; w=g.uniform(-1,1,20); w=np.convolve(np.r_[w,w,w],np.ones(3)/3,'same')[20:40]
    for q in v: R=r*(1+.10*w*(1-q)+.55*np.exp(-q*h/.006)*(1+.5*w)); S.append(np.stack([R*np.cos(t),R*np.sin(t),0*t+q*h+.0015*w*(q>.99)],1))
    S.append(np.stack([r*.72*np.cos(t),r*.72*np.sin(t),0*t+h-.003],1)); loft(K,np.array(S),0,0.); K.tube([(0,0,h-.004),(.001,0,h+.006),(.004,.001,h+.011)],[.0011,.0011,.0008],6,m=1); return K
def flowers(g,n=17):
    """a bunch of dried mountain flowers, zero at the bottom of the jar. Kits: stems, petals"""
    S,P=Kit(),Kit()
    from skin import spl
    for i in range(n):
        a=g.uniform(0,2*np.pi); l=g.uniform(.17,.27); o=np.array([math.cos(a),math.sin(a),0]); b=-o*.018+Z3*.006; m=o*.022+Z3*.10; e=o*g.uniform(.05,.115)+Z3*l+g.normal(0,.012,3); q=spl(np.array([b,m,e]),12); S.tube(q,.0011,5,m=0); d=q[-1]-q[-2]; d/=np.linalg.norm(d); d=d+Z3*-.4*g.random(); d/=np.linalg.norm(d); u=np.cross(d,[.3,.2,1.]); u/=np.linalg.norm(u); w=np.cross(d,u); S.lathe(q[-1]-d*.002,d,[(0,.0012),(.003,.0045),(.006,.0040),(.008,.0004)],8,m=0); k=g.integers(7,12); R=g.uniform(.009,.017)
        for j in range(k): f=j*2*np.pi/k+g.normal(0,.12); c=math.cos(f)*u+math.sin(f)*w; s=-math.sin(f)*u+math.cos(f)*w; p0=q[-1]+d*.003; dr=g.uniform(-.2,.7); P.add([p0+c*.003,p0+c*R*.6+s*R*.20+d*R*dr*.35,p0+c*R+d*R*dr,p0+c*R*.6-s*R*.20+d*R*dr*.35],[[0,1,2,3]],0,g.random())
        if g.random()<.6: j=q[5]; c=g.normal(size=3); c/=np.linalg.norm(c); P.add([j,j+c*.012+Z3*.004,j+c*.026+Z3*.010,j+c*.013-Z3*.001],[[0,1,2,3]],1,g.random())
    return S,P
def jar():
    K=Kit(); K.lathe((0,0,0),(0,0,1.),[(0,.0005),(0,.034),(.003,.037),(.085,.037),(.098,.031),(.112,.031),(.113,.034),(.118,.034),(.118,.0305),(.098,.0285),(.084,.0345),(.005,.0345),(.004,.0005)],40,m=0); return K
def strokes(g,n=50):
    """strokes of chalk in groups of five, the oldest pale. Drawing in metres: list of (points, triangles, age)"""
    out=[]; x=0.
    for i in range(n):
        j=i%5
        if j==0 and i: x+=.052
        if j<4: a=np.array([x+j*.024+g.normal(0,.0015),g.normal(0,.003)]); b=a+[g.normal(0,.004),.085+g.normal(0,.006)]
        else: a=np.array([x-.014,.012+g.normal(0,.004)]); b=np.array([x+.088,.074+g.normal(0,.005)]); x+=.086
        d=b-a; l=np.linalg.norm(d); d/=l; s=np.array([-d[1],d[0]]); t=np.linspace(0,1,9); w=(.0030+.0012*np.sin(t*7+i)+g.normal(0,.0004,9))*(1-.5*np.abs(2*t-1)**6); p=a+d*(t*l)[:,None]+s*(.0012*np.sin(t*4+i))[:,None]; v=np.concatenate([p-s*w[:,None]/2,p+s*w[:,None]/2]); k=np.arange(8); f=np.concatenate([np.stack([k,k+1,k+10],1),np.stack([k,k+10,k+9],1)]); out.append((v+[-.69*(i//25),-.13*(i//25)],f,i/n))
    return out
def sandbag(g,squash=1.):
    """a filled sack that lies on its side: sewn end, folds, sagging. About .55 x .32 x .15, zero under its middle"""
    nu,nv=40,30; u,v=np.meshgrid(np.linspace(0,2*np.pi,nu,endpoint=False),np.linspace(-1,1,nv),indexing='ij'); e=np.clip(1-np.abs(v)**3.2,0,1)**.42; c,s=np.cos(u),np.sin(u); c=np.sign(c)*np.abs(c)**.78; s=np.sign(s)*np.abs(s)**.86; w,h=.165*(.93+.07*e),.074*squash; ear=ss(.86,1,np.abs(v)); P=np.stack([w*c*np.maximum(e,.62*ear+.10),.285*v,h*s*np.maximum(e,.06)],-1); q=P.reshape(-1,3); o=g.uniform(0,50); n=fbm(q[:,0]*1.2+o,q[:,1]*.6,q[:,2],scale=.10,oct=4,seed=21)*.016+fbm(q[:,0]+o,q[:,1]*2.,q[:,2],scale=.03,oct=3,seed=22)*.004*(1+3*np.abs(q[:,1])/.285); r=q*np.array([1,.0,1.]); r/=np.linalg.norm(r,axis=1,keepdims=True)+1e-9; q=q+r*n[:,None]; q[:,2]=np.where(q[:,2]<-h*.55,-h*.55+(q[:,2]+h*.55)*.25,q[:,2]); q[:,2]-=q[:,2].min(); P=q; i=np.arange(nu*(nv-1)); r_,c_=divmod(i,nv-1); f=np.stack([r_*nv+c_,((r_+1)%nu)*nv+c_,((r_+1)%nu)*nv+c_+1,r_*nv+c_+1],1); K=Kit(); K.add(P,f,0,g.random()); return right_out(K)
def rag(g,a=.30,b=.24):
    """a cloth that was dropped: folds lie on one another"""
    n,m=40,34; x,y=np.meshgrid(np.linspace(-a/2,a/2,n),np.linspace(-b/2,b/2,m),indexing='ij'); X,Y=x.ravel(),y.ravel(); o=g.uniform(0,30); d=np.stack([fbm(X+o,Y,0.,scale=.16,oct=3,seed=31),fbm(X+o,Y,3.,scale=.16,oct=3,seed=32)],1)*.10; h=ridged(X+o,Y*.8,0.,scale=.13,oct=3,seed=33); z=np.clip(h-.35,0,1)*.075+np.abs(fbm(X+o,Y,1.,scale=.05,oct=3,seed=34))*.012+.003; r=np.hypot(X/a,Y/b)*2; P=np.stack([X*(1-.25*np.exp(-r*r))+d[:,0],Y*(1-.2*np.exp(-r*r))+d[:,1],z*np.clip(1.4-r,.15,1)],1); K=Kit(); G_=P.reshape(n,m,3); K.grid(G_,0,np.full(n*m,.5),flip=True); K.grid(G_-[0,0,.0016],0,np.full(n*m,.5)); return K
def carton(w,d,h,g):
    """a small cardboard box with its lid ajar"""
    K=Kit(); K.box((0,0,h/2),(w,d,h),bev=.0015,m=0,a=g.random()); K.box((g.normal(0,.001),g.normal(0,.001),h-.012),(w+.005,d+.005,.026),bev=.0015,m=0,a=g.random()); return right_out(K)
