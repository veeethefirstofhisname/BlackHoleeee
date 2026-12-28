"""hiking signs, fences, the trough with running water, the open gate of the farm track. Zero point: the ground"""
from st_signs_kit import *; from st_signs_mat import I; from st_signs_rail import onpipe,ring; from st_signs_road import leaf
WAYS={'bridge_10':('Bridge','10 min'),'bridge_25':('Bridge','25 min'),'farm_5':('Farm','5 min'),'farm_20':('Farm','20 min'),'farm_45':('Farm','45 min'),'lake_40':('Lake','40 min'),'lake_5':('Lake','5 min'),'waterfall_30':('Waterfall','30 min'),'waterfall_12':('Waterfall','12 min')}
def waypost(K):
    onpipe(K,2.62,(),lean=(.035,-.02),r=.0285)
def way(n):
    """yellow arrow of sheet metal, both sides painted, fixed beside the pipe; it points to -x. Zero: middle of the pipe"""
    def f(K):
        K.SCREW=I.rust; w,h,t=.56,.150,.075; a,b=WAYS[n]; P=np.array([(-.045,-h/2),(w-t,-h/2),(w,0),(w-t,h/2),(-.045,h/2)]); g=K.g
        for s,(X,Y),y in((1,FR,.0335),(-1,BK,.0310)):
            q=P if s>0 else (P*[-1,1])[::-1]; board(K,q,(0,y,0),I.yellow,I.yellow,X,Y,th=.0012,screws=(),h=.012,chips=[(q[2][0]*.98,0,.012),(s*g.uniform(.1,.4),h/2,.008)],edge=.005); o=lambda u,z:(-u,y+s*.0016,z)
            words(K,a,.052,o(.115 if len(a)<6 else .150,.020) if 0 else o(.26,.022),I.black,X,Y); words(K,b,.028,o(.26,-.042),I.black,X,Y); z=np.array([(w-t-.012,-.018),(w-t+.020,0),(w-t-.012,.018)]); v=z if s>0 else z[::-1]
            K.add(np.c_[-z[:,0],np.full(3,y+s*.0016),z[:,1]],[[0,1,2,2]] if s>0 else [[0,2,1,1]],(0,s,0),None,I.black,0.,.5)
        for z in(-.045,.045): clamp(K,(0,0,z),.0285,I.zinc,I.rust,h=.022)
    return f
def rail_(K,a,b,r,m,seed,flat=.72,sag=.012):
    """a split or round rail, never straight, never round"""
    a,b=np.asarray(a,float),np.asarray(b,float); n=34; t=np.linspace(0,1,n); d=unit(b-a); u=unit(np.cross(d,(0,0,1.))); w=np.cross(u,d); an=np.linspace(0,2*np.pi,15); g=np.random.default_rng(seed); ph=g.uniform(0,6,3); C=a+(b-a)*t[:,None]+u*(.014*np.sin(t*4+ph[0]))[:,None]+w*(.012*np.sin(t*5+ph[1])-sag*4*t*(1-t))[:,None]; R=r*(1-.16*t)[:,None]*(1+.10*np.cos(an*2+ph[2])+.05*np.cos(an*3))[None]; V=C[:,None]+R[...,None]*(np.cos(an)[None,:,None]*u*flat+np.sin(an)[None,:,None]*w); V[:,-1]=V[:,0]; e=vn(V,.05,seed,2); V=V+unit(V-C[:,None])*(e*.0022)[...,None]; V[:,-1]=V[:,0]; L=t*np.linalg.norm(b-a); K.grid(V,uv=np.stack([np.broadcast_to(L[:,None],V.shape[:2]),np.broadcast_to(an*r,V.shape[:2])],-1)+g.random(2)*2,m=m,a=g.random(),c=.5+.4*np.clip(e,0,1))
    for i,s in((0,-1),(-1,1)): q=V[i][:-1]; k=len(q); c=q.mean(0)-d*s*.004*0; K.add(np.concatenate([q,[c]]),[[j,(j+1)%k,k,k] if s>0 else [(j+1)%k,j,k,k] for j in range(k)],d*s,np.c_[np.cos(an[:-1]),np.sin(an[:-1])].tolist()+[[0,0]],m,.35,.42)
def fpost(K,seed,x=0.,y=0.,h=1.18,r=.058,lean=(0,0)):
    """a larch post with a cut top, split by the sun"""
    g=np.random.default_rng(seed); n=36; z=np.linspace(-.55,h,n); an=np.linspace(0,2*np.pi,21); sp=g.uniform(0,6.28); q=(z+.55)/(h+.55); R=r*(1.04-.10*q)[:,None]*(1+.03*np.cos(an*2+sp)-.13*np.exp(-((np.angle(np.exp(1j*(an-sp))))/.055)**2)*np.clip((q-.45)/.3,0,1)[:,None]); C=np.c_[x+lean[0]*z+.01*np.sin(z*3+seed),y+lean[1]*z]; V=np.stack([C[:,None,0]+R*np.cos(an),C[:,None,1]+R*np.sin(an),np.repeat(z[:,None],21,1)],-1); e=vn(V*[1,1,.3],.04,seed,2); V[...,:2]+=(e*.0025)[...,None]*np.stack([np.cos(an),np.sin(an)],-1)[None]; tl=g.uniform(-.35,.35,2); V[-1,:,2]+=(V[-1,:,0]-C[-1,0])*tl[0]+(V[-1,:,1]-C[-1,1])*tl[1]; V[:,-1]=V[:,0]
    K.grid(V,uv=np.stack([np.repeat(z[:,None],21,1),np.broadcast_to(an*r,V.shape[:2])],-1)+g.random(2)*2,m=I.post,a=g.random(),c=.5+.4*np.clip(e,0,1)); t=V[-1][:-1]; k=len(t); K.add(np.concatenate([t,[t.mean(0)+[0,0,.004]]]),[[j,(j+1)%k,k,k] for j in range(k)],(0,0,1),np.r_[np.c_[np.cos(an[:-1]),np.sin(an[:-1])]*r,[[0,0]]],I.post,.6,.75)
def fence(i):
    """a post and three rails to the next one, 2.6 m along +y. 0 and 1 whole, 2: the lowest rail has fallen, moss"""
    def f(K):
        g=K.g; fpost(K,50+i,lean=((.02,.01),(-.05,.02),(.06,-.04))[i])
        for k,z in enumerate((.36,.70,1.02)):
            if i==2 and k==0: rail_(K,(.075,-.05,.36),(.16,2.46,.055),.043,I.post,70+i*3+k); continue
            rail_(K,(.085,-.17,z+g.normal(0,.025)),(.085,2.6+.12,z+g.normal(0,.025)),.043,(I.post,I.plank)[(i+k)%2],70+i*3+k); K.many([(.122,.0+g.normal(0,.01),z+q) for q in(-.012,.014)],[(1,0,.1)],rivet(.0055,.0022,8),m=I.rust)
    return f
def fence_post(K): fpost(K,58,lean=(.03,-.02))
def trough(K):
    """a trough cut out of one trunk, with a wooden pillar and a pipe that never stops. Along x; the cattle drink from +y"""
    g=K.g; L,R0,zc=2.70,.315,.42; n,m=80,40; x=np.linspace(-L/2,L/2,n); an=np.radians(np.linspace(38,-218,m)); r=R0*(1+.06*np.linspace(-1,1,n)); C=np.stack([np.repeat(x[:,None],m,1),r[:,None]*np.cos(an)[None],zc+r[:,None]*np.sin(an)[None]],-1); e=vn(C*[.25,1,1],.09,3,3); C[...,1:]+=(np.stack([np.cos(an),np.sin(an)],-1)[None])*(e*.012)[...,None]; UVx=lambda X:np.stack([X[...,0],X[...,2]+X[...,1]],-1)
    K.grid(C,uv=UVx(C),m=I.post,a=.55,c=.5+.35*np.clip(e,-.5,1)); w=C[:,0],C[:,-1]
    ri=.225; di=np.linspace(0,1,24); xi=np.linspace(-L/2+.13,L/2-.13,n); a2=np.radians(np.linspace(12,-192,m)); In=np.stack([np.repeat(xi[:,None],m,1),(ri*np.cos(a2))[None].repeat(n,0),zc+.10+.0*xi[:,None]+(ri*1.15*np.sin(a2))[None].repeat(n,0)],-1); E=np.clip((np.abs(xi)-(L/2-.32))/.19,0,1)**3; In[...,2]=np.where(In[...,2]<C[:,0,2].mean(),In[...,2]+(C[:,0,2].mean()-In[...,2])*E[:,None]*.95,In[...,2]); e2=vn(In,.07,5,2); In[...,2]+=e2*.006; K.grid(In,uv=UVx(In),m=I.post,a=.30,flip=True,c=.33+.2*np.clip(e2,0,1),w=0.)
    for s in(0,-1): A,B_=C[:,s],In[:,s]; T=np.stack([A*(1-t)+B_*t+[0,0,.012*math.sin(t*math.pi)] for t in np.linspace(0,1,6)],1); K.grid(T,uv=UVx(T),m=I.post,a=.6,c=np.repeat(np.array([[.8,.6,.55,.55,.7,.85]]),n,0),flip=s==0)          # the rim, polished by necks
    for s,i in((-1,0),(1,-1)): P=np.concatenate([C[i],In[i][::-1]]); o=C[i].mean(0); Q=C[i]; k=len(Q); K.add(np.concatenate([Q,[[Q[0,0],0,zc-.05]]]),[[j,j+1,k,k] if s<0 else [j+1,j,k,k] for j in range(k-1)],(s,0,0),np.r_[Q[:,1:]*1.,[[0,0]]],I.post,.3,.42); T=np.stack([C[i,0],In[i,0],[C[i,0,0],0,zc-.05],In[i,-1],C[i,-1]]); K.add(np.array([C[i,0],C[i,-1],[C[i,0,0],0,zc-.05]]),[[0,1,2,2] if s>0 else [1,0,2,2]],(s,0,0),None,I.post,.3,.42); zt=C[i,0,2]; q=In[i]; K.add(np.array([C[i,0],In[i,0],In[i,-1],C[i,-1]]),[[0,1,2,3] if s<0 else [3,2,1,0]],(0,0,1),None,I.post,.4,.6)
    WZ=C[:,0,2].mean()-.055; xs=np.linspace(-L/2+.17,L/2-.17,110); ys=np.linspace(-.222,.222,34); X,Y=np.meshgrid(xs,ys); d=np.hypot(X+.86,Y-.0); Z=WZ+.0045*np.exp(-d*2.4)*np.sin(d*52)+.0012*vn(np.stack([X,Y,0*X],-1),.10,8,2); K.grid(np.stack([X,Y,Z],-1),m=I.glass)
    for x in(-.88,.88): q=.30; [K.box((x,s*.17,.055),(.17,.20,.24),rot((1,0,0),s*20),r=.010,m=I.post,g=1,seg=2) for s in(-1,1)]; K.box((x,0,.03),(.19,.62,.11),r=.012,m=I.post,g=1,seg=2)
    fpost(K,61,x=-.86,y=-.47,h=1.30,r=.095); K.lathe((-.86,-.38,1.02),(0,1,0),[(-.03,.034),(.012,.034),(.016,.020),(.016,.0165)],24,I.iron,.002); from skin import spl; K.tube(spl([(-.86,-.40,1.02),(-.86,-.24,1.03),(-.86,-.13,1.025),(-.86,-.085,.985)],20),.0145,18,I.iron,ends='flat')
    t=np.linspace(0,1,26); an=np.linspace(0,2*np.pi,13); z=.98-(.98-WZ)*t; rr_=.0105*(1/(1+1.6*t))**.5*(1+.10*np.sin(t*42)); y=-.085+.055*np.sqrt(t); K.grid(np.stack([-.86+rr_[:,None]*np.cos(an),y[:,None]+rr_[:,None]*np.sin(an),np.repeat(z[:,None],13,1)],-1),m=I.glass,flip=True)
    K.tube([(1.12,.0,WZ-.16),(1.12,.0,WZ+.012)],.020,18,I.iron,ends='flat'); K.tube([(1.12,0,.35),(1.12,0,-.1)],.024,14,I.iron)                                       # the overflow
    for i in range(7): leaf(K,(g.uniform(-1.1,1.1),g.uniform(-.17,.17),WZ+.002),g,.022)
    for i in range(18): a=g.uniform(0,6.28); q=g.uniform(.55,1.0); s=g.uniform(.05,.13); P=ngon(s,9,g.uniform(0,40))*g.uniform(.75,1.2,(9,1))*[1.,.8]; stone(K,P,-.10,g.uniform(.015,.045),I.gran,taper=.35,top='dome',hs=.02,seed=100+i,h=.022,rough=.004,wear=.01,edge=.012,r=.02,moss=.6,damp=.35); L=K.L[-1]; v=L[0]+[g.uniform(-1.5,1.4),.40+abs(g.normal(0,.30)),-.022]; K.L[-1]=(v,*L[1:])     # stones trodden into the mud before it
def gate_posts(K):
    """two squared posts with hinge pins and a catch, 5.1 m apart along x: a cart with hay and a car pass"""
    for s in(-1,1): stone(K,rr(.30,.30,c=(s*2.55,0)),-.5,.03,I.conc,top='dome',hs=.03,seed=12+s,h=.035,wear=.02,rough=.006,edge=.03,r=.05,moss=.8); K.box((s*2.55,0,.66),(.175,.175,1.52),r=.012,m=I.post,g=2,ins=.014,seg=2); K.grid(np.array([[(s*2.55+a*.105,b*.105,1.42+.055*(1-max(abs(a),abs(b)))) for a in(-1,-.3,.3,1)] for b in(-1,-.3,.3,1)]),m=I.zinc)
    for z in(.42,1.12): [(K.cyl((s*2.43,0,z-.03),(s*2.43,0,z+.055),.010,14,m=I.iron),K.between((s*2.43-.035,-.018,z-.03),(s*2.43+.035,.018,z-.018),m=I.iron,r=.002)) for s in(-1,1)]
    chain(K,[(2.462,.02,1.30),(2.455,.03,1.2),(2.458,.02,1.05)],I.rust,.006,.034,.022)
def gate_leaf(K):
    """the leaf: five boards, a brace, strap hinges. Zero: the hinge line at the ground; the leaf goes along +x"""
    g=K.g; L=2.36
    for z in(.24,.47,.70,.93,1.16): K.box((L/2+.03,.0,z),(L-.02,.030,.115),rot((0,1,0),g.normal(.25,.15)),r=.004,m=I.plank,a=g.random(),g=0,ins=.012,seg=2)
    for x in(.10,L-.06,L/2): K.box((x,.031,.71),(.105,.034,1.10),r=.005,m=I.plank,g=2,ins=.010,seg=2); K.many([(x+q*.022,.048,z+q*.014) for z in(.24,.47,.70,.93,1.16) for q in(-1,1)],[(0,1,0)],rivet(.0065,.003,10),m=I.rust)
    a,b=np.array([.15,.031,.26]),np.array([L/2-.06,.031,1.13]); d=b-a; K.box((a+b)/2,(np.linalg.norm(d),.032,.090),rot((0,1,0),-math.degrees(math.atan2(d[2],d[0]))),r=.004,m=I.plank,g=0,ins=.01); a,b=np.array([L/2+.06,.031,.26]),np.array([L-.12,.031,1.13]); d=b-a; K.box((a+b)/2,(np.linalg.norm(d),.032,.090),rot((0,1,0),-math.degrees(math.atan2(d[2],d[0]))),r=.004,m=I.plank,g=0,ins=.01)
    for z in(.47,1.16): K.between((-.0,-.0215,z-.024),(.70,-.0155,z+.024),m=I.iron,r=.0015); K.many([(x,-.0215,z) for x in(.10,.30,.50,.65)],[(0,-1,0)],bolt(.011,.007),m=I.rust); K.cyl((-.004,-.018,z-.026),(-.004,-.018,z+.026),.016,16,m=I.iron)
    K.box((L-.06,-.026,1.02),(.05,.012,.15),r=.002,m=I.iron); K.tube([(L-.06,-.030,.97),(L-.06,-.070,.98),(L-.06,-.070,1.06),(L-.06,-.030,1.07)],.0065,10,I.iron)
def models():
    S=dict(waypost=waypost,fence_a=fence(0),fence_b=fence(1),fence_c=fence(2),fence_post=fence_post,trough=trough,gate_posts=gate_posts,gate_leaf=gate_leaf); S.update({'way_'+n:way(n) for n in WAYS}); return S
