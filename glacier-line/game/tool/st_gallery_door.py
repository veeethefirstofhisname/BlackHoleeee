"""iron door seven: front and passage of concrete, steel frame, the leaf with its rubber seal, bars and hinges, the hand wheel, fresh grease.
Frame of the door: right, ahead (into the mountain), up; zero in the middle of the inner side of the frame at metre 8.80 of the gallery. The leaf has its zero point at the hinge"""
from st_gallery_base import *
import st_gallery_tube as TB
U0=8.80; MD=WAY.M(U0); OX,Z0,Z1,RC=.50,.07,2.07,.15                                      # opening: half width, sill, top, round corners
PW,PH,Y0,Y1=.67,2.20,-2.72,-.18                                                          # the passage in front: half width, height, from, to
HX,HY=-.615,.065; WX,WZ,WY=.0,1.10,-.118                                                 # axis of the hinge; middle of the wheel
MH=both(MD,move(HX,HY,0.)); MW=both(MD,move(WX,WY,WZ))
SLOPE=(float(WAY.p(U0-2.7)[2])-float(WAY.p(U0)[2]))/2.7                                   # the floor falls inwards
def outline(off=0.,m=14,k=9):
    """the opening as a closed line with round corners, moved outwards by off: points (x,z) and directions outwards, always the same number"""
    r=max(RC+off,.012); q=RC-r+off; X,Z,N=[],[],[]; cs=[(OX-RC,Z0+RC,-90),(OX-RC,Z1-RC,0),(-OX+RC,Z1-RC,90),(-OX+RC,Z0+RC,180)]
    for i,(cx,cz,a) in enumerate(cs):
        t=np.radians(np.linspace(a,a+90,k)); X+=(cx+r*np.cos(t)).tolist(); Z+=(cz+r*np.sin(t)).tolist(); N+=np.stack([np.cos(t),np.sin(t)],1).tolist(); nx=cs[(i+1)%4]; t1=math.radians(a+90); p=np.array([cx+r*math.cos(t1),cz+r*math.sin(t1)]); q=np.array([nx[0]+r*math.cos(t1),nx[1]+r*math.sin(t1)]); w=np.linspace(0,1,m+2)[1:-1,None]; e=p*(1-w)+q*w; X+=e[:,0].tolist(); Z+=e[:,1].tolist(); N+=[[math.cos(t1),math.sin(t1)]]*m
    return np.stack([X,Z],1),np.array(N)
def sweep(K,rings,m=0,a=0.,shift=(0.,0.,0.),closed=True):
    """a profile led around the opening: rings of (outwards, ahead[, rubbed])"""
    S=[]; A_=[]
    for q in rings: p,_=outline(q[0]); S.append(np.stack([p[:,0],np.full(len(p),q[1]),p[:,1]],1)+shift); A_.append(np.full(len(p),q[2] if len(q)>2 else a))
    if closed: S.append(S[0]); A_.append(A_[0])
    S=np.array(S); n,k=S.shape[:2]; i=np.arange((n-1)*k); r,c=divmod(i,k); q=np.stack([r*k+c,r*k+(c+1)%k,(r+1)*k+(c+1)%k,(r+1)*k+c],1); K.add(S.reshape(-1,3),q,m,np.concatenate(A_)); return K
def frame():
    """steel frame in the concrete, its half of the hinges"""
    K=Kit(); sweep(K,[(.172,-.170),(.172,-.186),(.168,-.192),(.006,-.192),(.0,-.186),(.0,-.006),(.006,.0),(.098,.0),(.102,-.004),(.102,-.02),(.02,-.02),(.02,-.170)]); p,n=outline(.112); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    for t in np.arange(.06,d[-1],.205): q=[np.interp(t,d,p[:,i]) for i in(0,1)]; q[1]>.12 and bolt(K,(q[0],-.191,q[1]),(0,-1,0),.0085,.020,0,.0155,.05)
    for z in HINGES:
        for s in(-1,1): K.cyl((HX,HY,z+s*.052),(HX,HY,z+s*.150),.0345,28,m=0,a=.02); K.cyl((HX,HY,z+s*.150),(HX,HY,z+s*.166),.028,20,m=0); K.box((HX+.016-.05,.030,z+s*.101),(.075,.068,.096),bev=.004,m=0)
        K.box((HX-.02,.009,z),(.135,.018,.36),bev=.003,m=0); [bolt(K,(HX-.055,.017,z+q),(0,1,0),.008,.018,0,.0145) for q in(-.145,.145)]
    return right_out(K)
HINGES=(.42,1.70)
def leaf():
    """the leaf seen from its hinge. Materials: 0 painted steel, 1 rubber"""
    K=Kit(); o=np.array([-HX,-HY,0.]); y0,y1=.013,.132; E_=.068
    # the body: two skins and the edge, with a real rounding
    S=[]
    for off,y in((E_-.30,y0),(E_-.06,y0),(E_-.006,y0),(E_-.0018,y0+.0018),(E_,y0+.006),(E_,y1-.006),(E_-.0018,y1-.0018),(E_-.006,y1),(E_-.06,y1),(E_-.30,y1)):
        p,_=outline(max(off,-.149) if off<-.1 else off); S.append(np.stack([p[:,0],np.full(len(p),y),p[:,1]],1)+o)
    loft(K,np.array(S),0,.04)
    bar=lambda c,s,bev=.003,a=.05:K.box(np.asarray(c)+o,s,bev=bev,m=0,a=a); riv=lambda p,d,r=.0125:dome(K,np.asarray(p)+o,d,r)
    for z in(.40,1.86): bar((0,y0-.005,z),(.925,.012,.075),.0025); [riv((x,y0-.011,z),(0,-1,0)) for x in np.linspace(-.42,.42,9)]
    p,_=outline(-.052); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    for t in np.arange(.05,d[-1],.118): q=[np.interp(t,d,p[:,i]) for i in(0,1)]; riv((q[0],y0,q[1]),(0,-1,0),.0095)
    # boss and shaft of the wheel, two short bars that stop it
    K.cyl(np.array([WX,y0+.004,WZ])+o,np.array([WX,y0-.012,WZ])+o,.092,40,m=0,a=.05); K.cyl(np.array([WX,y0-.012,WZ])+o,np.array([WX,y0-.052,WZ])+o,.046,32,m=0,a=.05); K.cyl(np.array([WX,y0-.052,WZ])+o,np.array([WX,WY+.004,WZ])+o,.0165,24,m=0,a=.8); [bolt(K,np.array([WX+.072*math.cos(t),y0-.011,WZ+.072*math.sin(t)])+o,(0,-1,0),.006,.014,0,.0105) for t in np.radians(np.arange(6)*60.+30)]
    # the inner side: frame of channels, bars that the wheel moves, wedges
    for z in(.16,.76,1.40,1.98): bar((0,y1+.026,z),(1.0,.052,.055))
    for x in(-.40,.40): bar((x,y1+.022,1.07),(.05,.044,1.76))
    K.cyl(np.array([WX,y1,WZ])+o,np.array([WX,y1+.075,WZ])+o,.062,32,m=0)
    for t in np.radians((22,90,158,202,270,338)): e=np.array([WX+.50*math.cos(t),y1+.062,WZ+(.90 if abs(math.sin(t))>.9 else .52)*math.sin(t)]); pipe(K,np.array([np.array([WX+.05*math.cos(t),y1+.062,WZ+.05*math.sin(t)])+o,e+o]),.0125,12,0,.1); bar(e+[0,-.028,0],(.07,.05,.07),.004)
    # hinges: straps over the back, eyes around the pin
    for z in HINGES:
        bar((-.30,y1+.007,z),(.56,.016,.088),.003); [bolt(K,np.array([x,y1+.014,z+s*.022])+o,(0,1,0),.009,.020,0,.0165) for x in(-.50,-.36,-.20,-.06) for s in(-1,1)]; K.box((.028,.0,z),(.062,.060,.094),bev=.004,m=0); K.cyl((0,0,z-.049),(0,0,z+.049),.0345,28,m=0,a=.05)
    right_out(K); R=Kit(); sweep(R,[(.034,.0135),(.034,.004),(.038,-.0005),(.046,-.0005),(.050,.004),(.050,.0135)],1,0.,o); right_out(R); K.V+=[*R.V]; n=sum(map(len,K.V))-sum(map(len,R.V)); K.Q+=[q+n for q in R.Q]; K.QM+=[*R.QM]; K.A+=[*R.A]; return K
def dome(K,p,d,r):
    """the round head of a rivet"""
    p,d=np.asarray(p,float),np.asarray(d,float); x=np.cross(d,Z3 if abs(d[2])<.9 else [1.,0,0]); x/=np.linalg.norm(x); y=np.cross(d,x); t=np.linspace(0,2*np.pi,14,endpoint=False); c=np.cos(t)[:,None]*x+np.sin(t)[:,None]*y; loft(K,np.array([p-d*.002+c*r,p+d*r*.22+c*r*.97,p+d*r*.46+c*r*.72,p+d*r*.60+c*r*.30]),0,.12)
def wheel(shift=(0,0,0)):
    """the hand wheel: rim, five spokes that lean towards the door, hub with its nut. Its axis is y; it looks to -y"""
    K=Kit(); t=np.linspace(0,2*np.pi,97); R=.205; P=np.stack([R*np.cos(t),0*t,R*np.sin(t)],1); r=.0150+.0012*np.cos(t*20)                                       # a wavy rim for wet hands
    T=np.stack([-np.sin(t),0*t,np.cos(t)],1); C=np.stack([np.cos(t),0*t,np.sin(t)],1); w=np.linspace(0,2*np.pi,20,endpoint=False); S=np.array([P[i]+(np.cos(w)[:,None]*C[i]+np.sin(w)[:,None]*np.array([0,1.,0]))*r[i] for i in range(len(t))]); loft(K,S,0,np.tile(.40+.18*np.cos(w-np.pi),(len(t),1)),(False,False))
    for q in np.arange(5)*2*np.pi/5+.3:
        c,s=math.cos(q),math.sin(q); L=np.array([[.030,.030],[.070,.026],[.120,.012],[.165,.003],[.2,.0]]); e=np.linspace(0,1,14); l=np.interp(e,np.linspace(0,1,5),L[:,0]); y=np.interp(e,np.linspace(0,1,5),L[:,1]); W_=np.interp(e,[0,.5,1],[.016,.0115,.0145]); th=np.interp(e,[0,1],[.009,.007]); a=np.linspace(0,2*np.pi,14,endpoint=False); S=[np.array([l_*c,y_,l_*s])+np.cos(a)[:,None]*np.array([-s,0,c])*w_+np.sin(a)[:,None]*np.array([0,1.,0])*t_ for l_,y_,w_,t_ in zip(l,y,W_,th)]; loft(K,np.array(S),0,.06)
    K.cyl((0,.052,0),(0,.004,0),.037,32,m=0,a=.1); K.cyl((0,.004,0),(0,-.002,0),.031,32,m=0,a=.2); K.cyl((0,-.002,0),(0,-.016,0),.0165,6,m=0,a=.3); right_out(K); K.V=[v+np.asarray(shift,float) for v in K.V]; return K
def seven(o=np.array([-HX,-HY,0.])):
    """the white number, sprayed through a stencil with two bridges, worn: v,f,layer (seen from the hinge)"""
    h=.0032; X,Z=np.meshgrid(np.arange(-.125,.126,h),np.arange(-.20,.201,h),indexing='ij'); x,z=X.ravel(),Z.ravel(); top=np.maximum(np.abs(x)-.098,np.abs(z-.148)-.026); t=np.clip((z+.176)/.29,0,1); cx=-.030+.106*t**1.25; st=np.maximum(np.abs(x-cx)-.030,np.abs(z+.031)-.145); st=np.maximum(st,.007-np.abs(z+.052)); d=np.minimum(top,st); wear=fbm(x,z,0*x,scale=.030,oct=5,seed=77)+.8*fbm(x,z,0*x+3,scale=.16,oct=3,seed=78)
    g=np.minimum(-d+.0012*fbm(x,z,0*x+9,scale=.012,oct=3,seed=79),(.50-wear)*.02); v=np.c_[x+.0,np.full(len(x),.0),z+1.585]; f=gridf(*X.shape); f=facing(v,f,np.array([0,-1.,0])); v,f,L,_=cut(v,f,np.zeros((len(v),1)),g); v[:,1]=.013-.0007; return v+o,f,L
def grease(seed=3):
    """yellow brown grease: pressed out of the gap beside the hinges, seen from outside, and around the pins inside. Two lists of (v,f): on the leaf (seen from the hinge), on the frame (seen from the door)"""
    g=np.random.default_rng(seed); o=np.array([-HX,-HY,0.]); d,f0=(lambda q:(q[0],q[1]))(__import__('st_gallery_base')._ball(2)); out=[[],[]]
    def blob(p,s,which,ax=None):
        v=d*np.asarray(s); n=d; w=fbm(v[:,0]+p[0]*9,v[:,1]+p[1]*9,v[:,2]+p[2]*9,scale=.018,oct=3,seed=seed); v=v+n*(w*.30*min(s))[:,None]; out[which].append((v+np.asarray(p),f0))
    for z in HINGES:                                                                     # wiped flat with a finger along the gap, a few lumps, one run
        for i in range(16): q=z+.062-.0082*i; blob(np.array([-.4965+g.uniform(-.002,.003),.0130,q+g.normal(0,.002)])+o,(g.uniform(.0050,.0085),g.uniform(.0010,.0022),g.uniform(.008,.013)),0)
        for i in range(3): blob(np.array([-.495+g.uniform(-.002,.004),.0125,z+g.normal(0,.04)])+o,(g.uniform(.005,.008),g.uniform(.0025,.004),g.uniform(.006,.010)),0)
        l=g.uniform(.05,.10); [blob(np.array([-.4935+.001*math.sin(e*5),.0132,z-.066-l*e])+o,(.0032*(1-.45*e),.0011+.0010*(e>.93),.009),0) for e in np.linspace(0,1,9)]
        for s in(-1,1):
            for t in np.arange(0,2*np.pi,.34): blob((HX+.0345*math.cos(t),HY+.0345*math.sin(t),z+s*.0505+g.normal(0,.0012)),(g.uniform(.0045,.0085),g.uniform(.0045,.0085),g.uniform(.0025,.0050)),1)
            for i in range(2): t=g.uniform(-.9,.9); blob((HX+.0355*math.cos(t),HY+.0355*math.sin(t),z+s*.062-.016*i),(.0035,.0035,.012),1)
    J=lambda P:(np.concatenate([v for v,_ in P]),np.concatenate([f+i*len(d) for i,(_,f) in enumerate(P)])); return J(out[0]),J(out[1])
# ---- concrete
def passage():
    """front, walls, roof and floor of the passage before the door; the wall around the frame inside. List of (v,f,layers a tone cr cav wet,uv) in the frame of the door"""
    out=[]; T=([.62,1.45],1.0); A_=lambda v,f,L,U:out.append((v,f,L,U)); w=(.10,.155); up=PH+.03
    A_(*boards(flat((-PW,0,0),(0,1.,0),Z3),Y0,Y1,-.12,PH,11,w,2.6,.14,T)); A_(*boards(flat((PW,0,0),(0,-1.,0),Z3),-Y1,-Y0,-.12,PH,12,w,2.6,.14,T)); A_(*boards(flat((0,0,PH),(0,1.,0),(1.,0,0)),Y0,Y1,-PW,PW,13,w,2.6,.14))
    A_(*boards(flat((0,Y0,0),(1.,0,0),Z3),-2.35,-PW,-.55,PH,14,w,1.8,.14,T)); A_(*boards(flat((0,Y0,0),(1.,0,0),Z3),PW,2.35,-.55,PH,15,w,1.8,.14,T)); A_(*boards(flat((0,Y0,0),(1.,0,0),Z3),-2.35,2.35,PH,3.35,16,w,2.4,.14,([2.75],1.0)))
    zf0=-.12; A_(*chamfer([(-PW,Y0,zf0),(-PW,Y0,PH),(PW,Y0,PH),(PW,Y0,zf0)],[(-1.,0,0),(-1.,0,1.),(1.,0,1.),(1.,0,0)],(0,1.,0),.020,7))
    x=np.linspace(-PW-.04,PW+.04,48); y=np.linspace(Y0-.05,-.15,88); X,Y=np.meshgrid(x,y,indexing='ij'); q=(X.ravel(),Y.ravel(),0*X.ravel()); n=lambda s,sd,o=4:fbm(*q,scale=s,oct=o,seed=sd).reshape(X.shape); e=ss(.10,0,PW-np.abs(X)); z=-SLOPE*Y+.004*n(.5,601)+.0016*n(.05,602)+.006*e*(1+n(.2,603)); v=np.stack([X,Y,z],-1).reshape(-1,3); L=np.stack([.45+0*X,np.clip(.42+.45*e+.5*n(.5,604),0,1),np.clip(3*np.abs(n(.8,605))-2.2,0,0)+0*X,0*X,np.clip(.55+.6*n(.6,606)-.25*ss(-2.,-.6,Y),0,1)],-1).reshape(-1,5); A_(v,facing(v,gridf(48,88),Z3),L,np.stack([X.ravel(),Y.ravel()],1))
    # behind the flange: the wall in which the frame sits
    th=np.linspace(0,2*np.pi,161); c=np.array([0,1.05]); d=np.stack([np.sin(th),-np.cos(th)],1); p,_=outline(.12); a=ray2(p,c,d); q=np.array([(-PW-.03,-.2),(PW+.03,-.2),(PW+.03,PH+.03),(-PW-.03,PH+.03)]); b=ray2(q,c,d); k=np.linspace(0,1,5); R=a[None]*(1-k[:,None])+b[None]*k[:,None]; X=c[0]+R*d[:,0]; Z=c[1]+R*d[:,1]; v=np.stack([X,-.166+.004*fbm(X.ravel(),0*X.ravel(),Z.ravel(),scale=.3,oct=3,seed=608).reshape(X.shape),Z],-1).reshape(-1,3); L=np.stack([.45+0*X,.35+0*X,0*X,0*X,.25+0*X],-1).reshape(-1,5); A_(v,facing(v,gridf(5,161),np.array([0,-1.,0])),L,np.stack([Z.ravel(),X.ravel()],1))
    # inside: the wall between the frame and the vault
    th=np.linspace(0,2*np.pi,241); c=np.array([0,1.05]); d=np.stack([np.sin(th),-np.cos(th)],1); p,_=outline(.095); a=ray2(p,c,d); s=np.linspace(0,TB.CASTP.S,500); n_,h_,_,_=TB.CASTP(s); q=np.concatenate([np.stack([n_,h_],1)[::-1]*[1.02,1.]+[0,.02],[[-1.10,-.35],[1.10,-.35]]]); b=ray2(q,c,d); k=np.r_[0,.05,np.linspace(.15,1,12)]; R=a[None]*(1-k[:,None])+b[None]*k[:,None]; X=c[0]+R*d[:,0]; Z=c[1]+R*d[:,1]; v=np.stack([X,.004-.004*fbm(X.ravel(),0*X.ravel(),Z.ravel(),scale=.4,oct=4,seed=607).reshape(X.shape),Z],-1).reshape(-1,3); f=facing(v,gridf(len(k),241),np.array([0,1.,0])); L=np.stack([.55+0*X,np.clip(.2+.5*ss(.5,0,Z),0,1),0*X,0*X,.25+0*X],-1).reshape(-1,5); A_(v,f,L,np.stack([Z.ravel(),X.ravel()],1))
    for i,(v,f,L,U) in enumerate(out):
        L=L.copy(); m=fbm(v[:,0],v[:,1],v[:,2],scale=.9,oct=4,seed=610); st=fbm(v[:,0],v[:,1],v[:,2]*.18,scale=.8,oct=4,seed=611); out_=ss(-1.4,-2.72,v[:,1]); L[:,1]=np.clip(L[:,1]+.10+.35*np.clip(m,-.2,1)+.45*(1-ss(-.1,.35,v[:,2]+.2*m))+.12*out_,0,1); L[:,4]=np.clip(L[:,4]+.22+.45*out_+.9*st,0,1); out[i]=(v,f,L,U)
    return out
def ray2(p,c,d):
    """distance from c along the directions d to the closed line p"""
    a,b=p-c,np.roll(p,-1,0)-c; e=b-a; den=d[:,None,0]*e[None,:,1]-d[:,None,1]*e[None,:,0]; den=np.where(np.abs(den)<1e-12,1e-12,den); t=(a[None,:,0]*e[None,:,1]-a[None,:,1]*e[None,:,0])/den; u=(a[None,:,0]*d[:,None,1]-a[None,:,1]*d[:,None,0])/den; t=np.where((u>=-1e-6)&(u<=1+1e-6)&(t>0),t,1e9); return t.min(1)
