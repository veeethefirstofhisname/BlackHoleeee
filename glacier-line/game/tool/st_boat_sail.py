"""two small sailing boats for the lake, about 1970: smooth hull, laid deck, a low cabin, open cockpit, wooden mast with its wires, sails sewn of cloths that stand full of wind.
Bow = +y, wind from the left, so the sails stand to the right (+x); z = 0 is the surface of the lake, as it was with the sails of the film"""
from st_boat_hull import *
from st_boat_motor import loft,egg
def surf(K,X,m,out,c=.5,w=0.,a=None):
    """a curved sheet with exact normals; out: which way is outside, a direction for all or one for every point"""
    X=np.asarray(X,float); N=unit(np.cross(np.gradient(X,axis=1),np.gradient(X,axis=0))); o=np.broadcast_to(np.asarray(out,float),X.shape); s=np.sign((N*o).sum(-1,keepdims=True)); s=np.where(s==0,1,s); K.grid(X,None,m,a,c,w,n=(N*s).reshape(-1,3)); return N*s
class Yacht:
    def __init__(s,L,B): s.L,s.B=L,B; s.k=L/7.6
    def hb(s,y): u=np.clip((s.L/2-np.asarray(y,float))/s.L,0,1); return s.B/2*np.where(u<.56,np.maximum(1-(1-np.minimum(u/.56,1))**1.9,0),1-.34*(np.maximum(u-.56,0)/.44)**2.0)
    def sheer(s,y): u=np.clip((s.L/2-np.asarray(y,float))/s.L,0,1); return .80+.38*(1-u)**2.3+.07*u**2.4
    def keel(s,y): u=np.clip((s.L/2-np.asarray(y,float))/s.L,0,1); return -.30*np.clip(np.sin(np.pi*np.clip(u*1.02+.02,0,1)),0,1)**.6+.80*np.maximum(.10-u,0)/.10*.9+.22*np.maximum(u-.80,0)/.20
    def hx(s,y,z):
        k,t=s.keel(y),s.sheer(y); q=np.clip((z-k)/np.maximum(t-k,1e-6),0,1); return np.maximum(s.hb(y)*(1-(1-q)**2.7)**(1/1.9),.0)*(1-.035*q**3)+.012
def hull(K,Y,top,bottom,oak,steel):
    ys=np.r_[np.linspace(-Y.L/2,Y.L/2-.9,40),Y.L/2-.9*(1-np.linspace(0,1,21)[1:])**1.5-.002]; wl=.055
    for sd in(1,-1):
        for lo,hi,m,n in((wl,None,top,20),(None,wl,bottom,16)):
            X=[]
            for y in ys: k,t=float(Y.keel(y)),float(Y.sheer(y)); a=max(k,wl) if lo is not None else k; b=t if hi is None else max(wl,k); zz=a+(b-a)*np.linspace(0,1,n)**(1. if lo is not None else 1.8); X.append(np.stack([sd*Y.hx(y,zz),np.full(n,y),zz],1))
            X=np.array(X); surf(K,X,m,(sd,0,-.2),a=.4)
        for z0,h in((wl+.02,.035),):                                                       # a thin line above the water
            q=ys[Y.keel(ys)<z0]; X=np.array([[(sd*(float(Y.hx(y,z))+.0012),y,z) for z in(z0,z0+h)] for y in q]); K.grid(X,None,oak[1],.5,.5,0.,n=np.tile((sd,0,0),(X.shape[0]*2,1)))
        P=np.stack([sd*(Y.hx(ys,Y.sheer(ys))-.012),ys,Y.sheer(ys)+.016],1); K.sweep(rect(.034,.050,.008),P,(0,0,1),oak[0],cap=.004)          # rail around the deck
    y=-Y.L/2; z=np.linspace(float(Y.keel(y)),float(Y.sheer(y)),20); x=Y.hx(y,z); poly=np.concatenate([np.c_[x,z],np.c_[-x[::-1],z[::-1]]]); K.plate(poly,.03,(0,y+.012,0),(1,0,0),(0,0,1),r=.006,m=oak[0],g=0)
    F=np.array([(1.6*Y.k,-.28),(1.1*Y.k,-.42),(.6*Y.k,-.45),(-2.7*Y.k,-.45),(-2.95*Y.k,-.20),(-2.6*Y.k,-.16)]); K.plate(F if area(F)>0 else F[::-1],.10,(-.05,0,0),(0,1,0),(0,0,1),r=.03,cr=.05,m=bottom)
    R=np.array([(y-.02,.95),(y-.13,.95),(y-.20,.30),(y-.24,-.44),(y-.05,-.44),(y-.02,.0)]); K.plate(R if area(R)>0 else R[::-1],.034,(-.017,0,0),(0,1,0),(0,0,1),r=.008,cr=.03,m=oak[0],g=1); [K.lathe((0,y-.018,z),(0,0,1),[(0,.020),(.05,.020)],14,steel) for z in(.20,.62)]
def deck(K,Y,teak,oak,cream,steel,glass):
    """planks along the boat, the cabin, the open cockpit with benches"""
    k=Y.k; cab=(-.55*k,1.55*k,.62*k); cock=(-3.05*k,-.55*k,.60*k); w=.064; g=.005; n=int(Y.B/(w+g))+1; lim=lambda y:Y.hx(y,Y.sheer(y))-.028; z=lambda x,y:Y.sheer(y)+.004+.035*(1-(x/Y.B*2)**2)
    for i in range(n):
        c=(i-(n-1)/2)*(w+g); l,r=c-w/2,c+w/2; S=[(-Y.L/2+.03,Y.L/2-.10)]
        for a,b,h in(cab,cock):
            e=min(abs(l),abs(r)) if l*r>0 else 0.; yy=np.linspace(a,b,200); open_=h*(1-.22*ss(yy,b-.9*k,b))*(.95 if h==cab[2] else 1.) if h==cab[2] else np.full(200,h); q_=np.where(e<open_-.012)[0]
            if len(q_): b=float(yy[q_[-1]]); S=[q for p,s in S for q in((p,min(s,a)),(max(p,b),s)) if q[1]-q[0]>.10]
        for a,b in S: ys=np.linspace(a,b,max(int((b-a)/(.32 if max(abs(l),abs(r))<Y.B/2-.42 else .07)),4)); slab(K,ys,np.maximum(l,-lim(ys)),np.minimum(r,lim(ys)),z(c,ys),.018,teak,.0018,w=.35)
    ca,cb,ch=cab; oa,ob,oh=cock; yy=np.unique(np.r_[np.linspace(-Y.L/2+.02,Y.L/2-.12,60),oa,oa-.002,cb,cb+.002,ob]); wide=np.where((yy>=oa)&(yy<ob),oh,np.where((yy>=ob)&(yy<=cb),ch*(1-.22*ss(yy,cb-.9*k,cb))*.95,0.))
    for sd in(1,-1): X=np.array([[(sd*x,y,float(z(x,y))-.012) for x in np.linspace(min(i,float(lim(y))),float(lim(y))+.012,7)] for y,i in zip(yy,wide)]); surf(K,X,I.black,(0,0,1),a=.5)          # the tarred seams, and nothing shows through beside the last plank
    a,b,h=cab; zt=.30; ys=np.linspace(a,b,26); t=np.linspace(-1,1,29); X=np.array([[(q*(h*(1-.22*ss(y,b-.9*k,b)))*(1-.05),y,float(Y.sheer(y))+zt*(1-.30*ss(y,b-.7*k,b))+.075*(1-q*q)) for q in t] for y in ys]); surf(K,X,cream,(0,0,1),a=.5,w=.2)
    for sd in(1,-1):
        P=X[:,-1 if sd>0 else 0]; lo=np.stack([sd*(np.abs(P[:,0])+.012),ys,Y.sheer(ys)-.01],1); surf(K,np.stack([lo+(P-lo)*q for q in np.linspace(0,1,5)],1),oak[0],(sd,0,.1),a=.45); K.sweep(rect(.030,.026,.008),P+[sd*.004,0,-.002],(0,0,1),oak[0],cap=.004)
        for y in np.linspace(a+.42*k,b-.62*k,3): x=float(np.interp(y,ys,np.abs(lo[:,0])*.5+np.abs(P[:,0])*.5)); q=float(np.interp(y,ys,lo[:,2]*.42+P[:,2]*.58)); e=.105; O=[(e*math.cos(v)*1.5,.058*math.sin(v)) for v in np.linspace(0,2*np.pi,33)[:-1]]; K.plate(O if sd>0 else O,.006,(sd*(x+.004),y,q),(0,sd,0),(0,0,1),r=.002,m=steel); K.plate(np.array(O)*.82,.0072,(sd*(x+.0045),y,q),(0,sd,0),(0,0,1),r=.001,m=glass)
    f=np.concatenate([X[-1][:,[0,2]],[(X[-1][-1,0],float(Y.sheer(b))-.01),(X[-1][0,0],float(Y.sheer(b))-.01)]]); K.plate(f if area(f)>0 else f[::-1],.022,(0,b+.012,0),(1,0,0),(0,0,1),r=.004,m=oak[0],g=0)
    f=np.concatenate([X[0][:,[0,2]],[(X[0][-1,0],.22),(X[0][0,0],.22)]]); K.plate(f if area(f)>0 else f[::-1],.022,(0,a+.010,0),(1,0,0),(0,0,1),r=.004,m=oak[0],g=0); K.box((0,a-.012,float(Y.sheer(a))+.02),(.56,.022,.62),r=.006,m=oak[0],g=0); [K.box((0,a-.024,float(Y.sheer(a))-.18+.15*j),(.50,.004,.006),r=.001,m=glass) for j in range(4)]; K.box((0,a+.36*k,float(Y.sheer(a))+zt+.092),(.60,.74*k,.030),r=.010,m=oak[0],g=1); [K.box((sd*.33,a+.40*k,float(Y.sheer(a))+zt+.076),(.030,1.05*k,.022),r=.006,m=oak[0],g=1) for sd in(1,-1)]
    a,b,h=cock; zf=.10; zs=.50
    for sd in(1,-1):
        K.box((sd*(h+.012),(a+b)/2,float(Y.sheer(-1.8))+.045),(.022,b-a,.21),r=.007,m=oak[0],g=1); K.box((sd*(h+.004),(a+b)/2,.40),(.018,b-a,.72),r=.004,m=oak[0],g=1); K.box((sd*(h-.215),(a+b)/2,(zs+zf)/2),(.018,b-a,zs-zf),r=.004,m=cream,g=1)
        for j in range(5): K.box((sd*(h-.185+.044*j),(a+b)/2,zs),(.038,b-a-.02,.020),r=.004,m=teak,g=1,w=.5)
    K.box((0,a-.006,.47),(2*h,.022,.86),r=.005,m=oak[0],g=0)
    K.box((0,(a+b)/2,zf-.03),(2*h-.40,b-a+.05,.012),r=.002,m=cream,g=1)
    for j in range(7): K.box((-.33*k+.11*k*j,(a+b)/2,zf),(.092*k,b-a-.02,.018),r=.003,m=teak,g=1,w=.6)
    for sd in(1,-1): p=np.array([sd*(h+.12),a+.95*k,float(Y.sheer(-2.))+.03]); K.lathe(p,(0,0,1),[(0,.058),(.012,.056),(.024,.042),(.070,.038),(.086,.050),(.094,.050),(.098,.030),(.098,0)],30,steel,.003); K.lathe(p+[0,.0,.030],(0,0,1),[(0,.0425),(.012,.0445),(.024,.0425)],22,oak[2]); cleat(K,(sd*(h+.14),a+.55*k,float(Y.sheer(-2.4))+.022),0,steel,1.1)
    cleat(K,(0,Y.L/2-.75*k,float(Y.sheer(Y.L/2-.75*k))+.042),0,steel,1.4); [fairlead(K,(sd*(float(Y.hx(Y.L/2-.45,Y.sheer(Y.L/2-.45)))-.02),Y.L/2-.45,float(Y.sheer(Y.L/2-.45))+.042),sd*32,steel) for sd in(1,-1)]
    P=[(sd*x,y,z_) for sd,x,y,z_ in((1,.42,Y.L/2-.95,.0),(1,.40,Y.L/2-.93,.50),(1,.13,Y.L/2-.10,.58),(-1,.13,Y.L/2-.10,.58),(-1,.40,Y.L/2-.93,.50),(-1,.42,Y.L/2-.95,.0))]; P=[(x,y,z_+float(Y.sheer(y))+.02) for x,y,z_ in P]; K.tube(bend(P,.10,7),.0125,12,steel); [K.tube([(sd*.17,Y.L/2-.22,float(Y.sheer(Y.L/2-.22))+.02),(sd*.165,Y.L/2-.20,float(Y.sheer(Y.L/2-.2))+.56)],.0115,12,steel) for sd in(1,-1)]
HEAD=9.55; MAST=.80
def cloth(K,luff,foot,h,belly,twist,m,seam,n=44,r=30,roach=0.,battens=0,foot_up=0.):
    """a sail: luff(v) gives the points of its front edge, foot its length below, v = 0 below, 1 at the head. Sails stand to +x"""
    v=np.linspace(0,1,n); u=np.linspace(0,1,r); X=np.zeros((n,r,3))
    for i,q in enumerate(v): p=np.asarray(luff(q),float); c=foot*(1-q)**(.92)+roach*math.sin(math.pi*min(q*1.02,1))*(1-q*.4)+.035; an=math.radians(twist[0]+(twist[1]-twist[0])*q); d=np.array([math.sin(an),-math.cos(an),0]); s=np.array([math.cos(an),math.sin(an),0]); f=belly*c*(u**.62*(1-u)**.9*2.05)*(1-.35*q); X[i]=p+d*(u*c)[:,None]+s*f[:,None]+np.array([0,0,foot_up])*(u*(1-q))[:,None]
    N=unit(np.cross(np.gradient(X,axis=1),np.gradient(X,axis=0))); N*=np.sign(N[...,0].mean()); a=.5
    for s in(1,-1): K.grid(X+N*s*.0009,None,m,a,.5,0.,n=(N*s).reshape(-1,3))
    at=lambda a,b:(lambda A:A)(np.stack([np.interp(a,v,np.array([np.interp(b,u,X[i,:,j]) for i in range(n)])) for j in range(3)],-1)); nt=lambda a,b:unit(np.stack([np.interp(a,v,np.array([np.interp(b,u,N[i,:,j]) for i in range(n)])) for j in range(3)],-1))
    uu=np.linspace(0,1,24)
    for q in np.arange(.095,.97,.098):                                                     # cloths are sewn across, square to the leech
        A=np.array([[at(min(q+.028*(1-b)+e,1),b)+0. for e in(-.0016,.0016)] for b in uu]); M=np.array([[nt(q,b)]*2 for b in uu])
        for s in(1,-1): K.grid(A+M*s*.0016,None,seam,.5,.35,0.,n=(M*s).reshape(-1,3))
    vv=np.linspace(0,1,40)
    for b,w_ in((.985,.026),(.010,.018)):
        A=np.array([[at(q,b)+(at(q,min(b+.02,1.))-at(q,b-.01 if b>.01 else 0.))*e for e in(-.5,.5)] for q in vv]); M=np.array([[nt(q,b)]*2 for q in vv]); [K.grid(A+M*s*.0018,None,seam,.5,.6,0.,n=(M*s).reshape(-1,3)) for s in(1,-1)]
    for j in range(battens):
        q=(j+1)/(battens+1.); bb=np.linspace(max(1-.62/(foot*(1-q)+.5),.25),.985,12); P=np.array([at(q,b) for b in bb]); M=np.array([nt(q,b) for b in bb]); [K.sweep(rect(.034,.004,.0012),P+M*s*.0024,M*s,seam,cap=None) for s in(1,-1)]
    return at,nt
def rig(K,Y,no,m_sail,m_seam,spar,steel,rope,oak,letter):
    k=Y.k; zd=float(Y.sheer(MAST))+.32; T=np.linspace(0,1,40); K.tube(np.stack([0*T,MAST-.02*T**2,zd-.02+(HEAD-zd)*T],1),.052-.018*T**2.5,18,spar,ends='flat'); K.lathe((0,MAST,zd-.03),(0,0,1),[(0,.085),(.02,.082),(.05,.062),(.05,.05)],24,steel,.003); K.lathe((0,MAST-.02,HEAD-.005),(0,0,1),[(0,.036),(.02,.036),(.024,0)],16,steel,.002)
    chain_=(1.06*Y.B/2-.13); zs=5.7
    for s in(1,-1):
        c=np.array([s*(float(Y.hx(MAST-.12,Y.sheer(MAST-.12)))-.06),MAST-.12,float(Y.sheer(MAST-.12))+.02]); c2=c+[0,-.34,0]; e=np.array([s*.52,MAST-.10,zs+.05]); K.tube([(s*.03,MAST,zs),e],.016,10,spar); top=(s*.02,MAST,9.05); low=(s*.03,MAST,zs-.10)
        for A in((c,e,top),(c2,low)): K.tube(np.array(A),.0032,6,steel); d=unit(np.asarray(A[1])-A[0]); K.lathe(np.asarray(A[0]),d,[(0,.004),(.0,.010),(.05,.010),(.052,.0065),(.20,.0065),(.202,.010),(.25,.010),(.25,.004)],12,steel,.001); K.box(np.asarray(A[0])-[0,0,.02],(.006,.040,.10),r=.002,m=steel)
    bow=np.array([0,Y.L/2-.05,float(Y.sheer(Y.L/2-.05))+.06]); st=np.array([0,MAST+.03,8.35]); K.tube([bow,st],.0034,6,steel); K.tube([(0,-Y.L/2+.02,float(Y.sheer(-Y.L/2))+.05),(0,MAST-.03,HEAD-.05)],.0030,6,steel)
    zb=1.72; bl=3.02*k; ang=math.radians(11); d=np.array([math.sin(ang),-math.cos(ang),0]); goose=np.array([0,MAST-.07,zb]); K.tube([goose,goose+d*.4,goose+d*(bl-.3),goose+d*(bl+.10)],np.array([.030,.043,.042,.032]),16,spar); K.lathe(goose-d*.03,d,[(0,.022),(.06,.022),(.06,.032),(.11,.032)],14,steel,.002)
    at,nt=cloth(K,lambda q:(0,MAST-.075-.02*q,zb+.10+(HEAD-.42-zb)*q),bl,HEAD,.105,(11,21),m_sail,m_seam,roach=.16,battens=4)
    F=lambda p:(lambda U:(np.array([at(a,b) for a,b in U]),-np.array([nt(a,b) for a,b in U])))(np.c_[.60+p[:,1]/(HEAD-zb),.24+p[:,0]/(bl*.46)])
    lettering(K,no,.34,F,letter,seed=8,off=.0030); G=lambda p:(lambda U:(np.array([at(a,b) for a,b in U]),np.array([nt(a,b) for a,b in U])))(np.c_[.53+p[:,1]/(HEAD-zb),.80-p[:,0]/(bl*.52)]); lettering(K,no,.34,G,letter,seed=9,off=.0030)
    J=lambda q:bow+(st-bow)*(.045+.86*q); at2,nt2=cloth(K,J,2.75*k,0,.120,(15,25),m_sail,m_seam,n=36,foot_up=.10); [K.tube([J(q)+[0,.012,0],J(q)+[0,-.006,.0]],.008,8,steel) for q in np.linspace(.02,.98,14)]
    e=goose+d*(bl*.86)+[0,0,-.045]; t=np.array([.10,-2.72*k,float(Y.sheer(-2.7))+.10]); g=np.array([.0,.02,0]); K.box((0,-3.02*k,float(Y.sheer(-3.))+.10),(1.18*k,.030,.035),r=.006,m=steel,g=0); t=np.array([.18,-3.02*k,float(Y.sheer(-3.))+.15]); [K.tube([e+g*i,t+g*i],.0050,7,rope) for i in(-1,0,1)]
    for p,q in((e,1),(t,-1)): K.box(p+[0,0,.02*q],(.032,.075,.060),r=.012,m=oak); K.lathe(p+[-.018,0,-.004*q],(1,0,0),[(0,0),(0,.013),(.036,.013),(.036,0)],16,steel,.002)
    K.tube(line([t+[0,0,-.02],(.10,-2.75*k,.75),(-.12,-2.45*k,.56),(-.32,-2.2*k,.53),(-.30,-2.0*k,.525)],30),.0050,7,rope); c=at2(0.,1.); w=np.array([.60*k+.12,-2.08*k,float(Y.sheer(-2.))+.09]); K.tube(line([c,c+(w-c)*.5+[.04,0,-.02],w],20),.0048,7,rope); K.tube([goose+[0,0,HEAD-zb-.6],goose+d*(bl)+[0,0,.04]],.0018,5,steel)
    y=-Y.L/2; K.sweep(rect(.032,.038,.010),line([(0,y-.10,.93),(0,y+.12,.955),(0.02,y+.8,.88),(-.10,y+1.62,.86)],24),(0,0,1),oak,cap=.006)
GRIP=(-.09,1.52,.862)                                                                      # hand on the tiller, seen from the stern
def yacht(L,B,seed,top,bottom,stripe,no):
    Y=Yacht(L,B); K=MK(seed); m=I; oak=(m.oak_b,stripe,m.rope); hull(K,Y,top,bottom,oak,m.chrome); deck(K,Y,m.seat_b,oak,m.cream,m.chrome,m.oil); rig(K,Y,no,m.sail,m.seam,m.loom,m.chrome,m.rope,m.oak_b,m.letter); return K
MODELS=dict(sail_0=lambda:yacht(7.6,2.40,81,I.gel,I.anti,I.letter,'J 14'),sail_1=lambda:yacht(6.4,2.10,82,I.navy,I.anti,I.letterw,'J 27'))
