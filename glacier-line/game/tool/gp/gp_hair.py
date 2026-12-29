"""gp_hair.py: hair that grows out of the skin of a person of the game, strand by strand. Used by gp.py; the settings stand in gp_cast.py under hair=.
A hairline is a height above the eyes for every direction around the head; behind it hair is thin and fine, further in it is full. Every hair starts at the skin, follows the way
hair lies there (away from the whorl, down at the sides, or towards the knot), stays above the skin and the hair below it, and joins its neighbours into locks.
Frame of the head: from the middle between the eyes, x to the left of the person, y backwards, z up; k is the size of the head (1: a grown-up)."""
import sys; sys.path.insert(0,'/tmp/claude-0/s/952884577171/scratchpad/b3d/py')
from cast import *
from scipy.spatial import cKDTree
import gzip
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1)); un=lambda a:a/(np.linalg.norm(a,axis=-1,keepdims=True)+1e-12)
def target(name,n=13380):
    """how far each point of the bare body moves with one control of the face: tells which points are the ear, the lips, the nose"""
    r=np.zeros(n)
    for f in glob.glob(TG+name+'.target.gz'):
        for l in gzip.open(f,'rt',errors='ignore'):
            q=l.split()
            if len(q)==4 and not l.startswith('#') and int(q[0])<n: r[int(q[0])]=np.linalg.norm([float(v) for v in q[1:]])
    return r/max(r.max(),1e-9)
# height of the hairline above the eyes (metres, head of size 1) for angles from the front (0) to the back (180): over the forehead, the round corner, the temple, the tip in front of the ear, over the ear, down behind it, the neck
LINE_M=([0,10,20,28,34,40,45,49,53,58,63,67,70,73,77,82,85,88,92,102,108,114,120,128,145,180],[.0690,.0692,.0692,.0682,.0655,.0590,.0500,.0400,.0305,.0215,.0135,.0050,-.0070,-.0200,-.0250,-.0245,-.0150,-.0030,.0040,.0040,-.0060,-.0240,-.0400,-.0530,-.0640,-.0690])
LINE_W=([0,10,20,28,35,41,46,50,54,58,62,65,68,72,77,81,84,88,92,102,108,114,120,128,145,180],[.0655,.0652,.0640,.0615,.0570,.0500,.0410,.0320,.0235,.0160,.0090,.0010,-.0090,-.0190,-.0235,-.0200,-.0120,-.0020,.0040,.0040,-.0060,-.0240,-.0400,-.0540,-.0660,-.0710])
class Head:
    def __init__(s,full,m,female=False,line=None,front=0.,recede=0.,seed=0,thin=0.):
        """full: the finished skin mesh, m: middle between the eyes; front: hairline higher by so much, recede: how far the corners of the forehead go up; line: another hairline (angles, heights), or a dict: ragged (1: as always, 2: wanders more, left and right each its own way), peak (metres that the middle comes down, negative), temple (below 1: the hair in front of the ear is full sooner), scalp (how strongly the roots are painted on the skin, 1)"""
        g=s.g=np.random.default_rng(seed); me=full.data; me.calc_loop_triangles(); T=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('vertices',T); T=T.reshape(-1,3); V=cov(full)-m; ear=np.zeros(len(V),bool) if 'ear' in me.attributes else np.maximum(target('ears/l-ear-scale-incr'),target('ears/r-ear-scale-incr')); s.earless=1.-np.array([q.value for q in me.attributes['ear'].data]) if 'ear' in me.attributes else 1.; ear=(lambda a:np.array([q.value for q in a.data])>.5)(me.attributes['ear']) if 'ear' in me.attributes else (ear>.03); s.thin=thin; ear=np.array([q.value for q in me.attributes['earw'].data])>.16 if 'earw' in me.attributes else ear; s.earless=1.-ear if 'earw' in me.attributes else s.earless; s.m=np.array(m); top=V[np.abs(V[:,0])<.03][:,2].max(); s.k=k=top/.115
        c=V[T].mean(1); keep=(c[:,2]>-.17*k)&(np.abs(c[:,0])<.12*k)&(c[:,1]>-.06*k)&(c[:,1]<.24*k); T=T[keep]; s.isear=ear[T].any(1); cr=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); A=np.linalg.norm(cr,axis=1); s.V,s.T,s.A,s.Nf=V,T,A,cr/(A[:,None]+1e-12); vn=np.empty(len(V)*3); me.vertices.foreach_get('normal',vn); s.VN=vn.reshape(-1,3)
        i,b=s.some(150000,~s.isear); s.P=(V[T[i]]*b[...,None]).sum(1); s.N=un((s.VN[T[i]]*b[...,None]).sum(1)); s.tree=cKDTree(s.P); o_=line if isinstance(line,dict) else {}; s.temple=o_.get('temple',1.); a,z=(None if o_ else line) or (LINE_W if female else LINE_M); a,z=np.array(a,float),np.array(z,float); z=z+front*np.interp(a,[30,50],[1.,0.])+recede*np.exp(-((a-31)/9.)**2)+recede*.45*np.exp(-((a-46)/7.)**2); s.la,s.lz=a,z; s.et=cKDTree((s.V[s.T[s.isear]].reshape(-1,3))[::2]) if s.isear.any() else None
        # true distance to the hairline along the skin, for every sample of the skin: positive where hair grows
        q=s.P/k; a_=np.degrees(np.arctan2(np.abs(q[:,0]),-(q[:,1]-.090))); sg=np.sign(q[:,0]); w=.0016*np.sin(a_*.21+1.7*sg)+.0011*np.sin(a_*.63+2.6*sg)+.0007*np.sin(a_*1.9+1.+sg); w=w+(o_.get('ragged',1.)-1)*(.0013*np.sin(a_*.34*sg+.9+seed)+.0010*np.sin(a_*.83*sg+2.2*seed)+.0008*np.sin(a_*1.47*sg+1.1*seed))+o_.get('peak',0.)*np.exp(-(a_/9.)**2); hair=q[:,2]+w>np.interp(a_,a,z); ti,to=cKDTree(s.P[hair]),cKDTree(s.P[~hair]); d=np.where(hair,to.query(s.P,workers=2)[0],-ti.query(s.P,workers=2)[0]); s.D=d[s.tree.query(s.P,k=16,workers=2)[1]].mean(1)
        if s.et is not None: e=s.et.query(s.P,distance_upper_bound=.03)[0]-.0022; s.D=np.minimum(s.D,np.where(a_>76,np.minimum(e*1.6,9.),9.))
        # which way leads into the hair
        j=s.tree.query(s.P[::12],k=60,workers=2)[1]; X=s.P[j]-s.P[::12][:,None]; dd=s.D[j]-s.D[::12][:,None]; G=np.einsum('nki,nk->ni',X,dd)/np.maximum((X**2).sum(2).sum(1)/2,1e-9)[:,None]; s.gt=cKDTree(s.P[::12]); s.G=un(G); s.flow=None; print(f'   head size {k:.3f}, ear points {int(ear.sum())}, skin samples {len(s.P)}, hair on {hair.mean():.2f} of them')
    def some(s,n,ok): p=s.A*ok; i=s.g.choice(len(s.T),n,p=p/p.sum()); return i,s.g.dirichlet((1,1,1),n)
    def inside(s,P):
        """metres from the hairline, more than 0 where hair grows"""
        d,j=s.tree.query(P,k=4,workers=2); w=1/(d+.0004); return (s.D[j]*w).sum(1)/w.sum(1)
    def inward(s,P): return s.G[s.gt.query(P,workers=2)[1]]
    def dense(s,P):
        """old hair is thin on top: how much of it is left"""
        q=P/s.k; return 1-s.thin*ss(.040,.078,q[:,2])*(1-.25*ss(.03,.0,q[:,1]))
    def roots(s,n,soft=(-.002,.010),spots=.35):
        """places on the scalp, thinner towards the hairline. returns points, normals, how far inside"""
        i,b=s.some(n*5,~s.isear); P=(s.V[s.T[i]]*b[...,None]).sum(1); d=s.inside(P); q=P/s.k; a_=np.degrees(np.arctan2(np.abs(q[:,0]),-(q[:,1]-.090))); wide=np.interp(a_,[36,52,66,86,100,120,180],[1.,.95*s.temple,.90*s.temple,.90*s.temple,.7,1.25,1.5]); c=np.floor(P/.0035).astype(np.int64); u=np.random.default_rng(5).normal(0,1,99991)[(c*[73856093,19349663,83492791]).sum(1)%99991]; w=ss(soft[0],soft[1],d/wide+u*.0012*spots/.35)*s.dense(P); k=np.nonzero(s.g.random(len(P))<w)[0]; far=cKDTree(s.V[s.T[s.isear]].reshape(-1,3)).query(P[k])[0] if s.isear.any() else np.full(len(k),1.); k=k[far>.0022][:n]; return P[k],un((s.VN[s.T[i[k]]]*b[k][...,None]).sum(1)),d[k]
    def skin(s,X): j=s.tree.query(X,workers=2)[1]; return s.P[j],s.N[j],((X-s.P[j])*s.N[j]).sum(1)
def locks(X,g,cell,strength,feat=None,ends=1.,own=None):
    """neighbouring hairs run together towards the tips: X (hairs, points, 3)"""
    n,m,_=X.shape; R=X[:,0]; c=np.floor(R/cell+g.uniform(0,1,3)).astype(np.int64); h=c[:,0]*73856093^c[:,1]*19349663^c[:,2]*83492791; o=g.permutation(n); G=np.sort(o[np.unique(h[o],return_index=True)[1]]); tip=X[:,-1]-R; f=lambda i:np.concatenate([R[i]/cell,un(tip[i])*1.4],1); j=cKDTree(f(G)).query(f(np.arange(n)),workers=2)[1]; q=G[j]; s=np.linspace(0,1,m)[None,:,None]; w=np.clip(strength*g.uniform(.45,1.15,n),0,.97)[:,None,None]*s**.85; off=(R-R[q])[:,None]*(1-.80*ends*s); return X+(X[q]+off-X)*w,j,len(G)
def smooth(X,r=1):
    for _ in range(r): X[:,1:-1]=.25*X[:,:-2]+.5*X[:,1:-1]+.25*X[:,2:]
    return X
def clear(H,X,upto,low=.0008):
    """no hair runs below the skin"""
    Q=X[:,1:upto].reshape(-1,3); p,nn,h=H.skin(Q); go=np.where(np.linalg.norm(Q-p,axis=1)<.02,np.maximum(0,low-h),0); X[:,1:upto]=(Q+nn*go[:,None]).reshape(len(X),-1,3); return X
def cells_(n,g): return g.normal(0,1,(n,1))
def cells(P,size,seed,k=4):
    """numbers of chance that neighbours share"""
    c=np.floor(P/size+.37*seed).astype(np.int64); return np.random.default_rng(seed).normal(0,1,(99991,k))[(c*[73856093,19349663,83492791]).sum(1)%99991]
def short(H,n=52000,top=.045,sides=.020,nape=.011,lift=.62,side_lift=.34,sweep=.45,front_up=.30,ahead=.75,vol=.012,whorl=(.012,.158,.082),mess=.16,lock=(.0068,.66),tiny=(.0022,.72),m=16,part=None,wave=0.,whorl_=1.,fade=1.):
    """short hair. top, sides, nape: lengths; lift: how steeply it leaves the skin (radians); sweep: to the right (+) or left (-) of the person on top; ahead: 1 brushed forward .. -1 combed back; front_up: how much more it stands up above the forehead; vol: how high the outermost hairs lie; mess: disorder
    The length is one smooth function of the place, the direction one smooth field: away from the whorl everywhere, bent by comb and gravity, so that there is no edge between top and sides."""
    g,k=H.g,H.k; cw=np.array(whorl); back=max(0.,-ahead); long_=np.clip((top-.010)/.030,0,1); P,N,d=H.roots(n,(-.0015,.0085)); n=len(P); q=P/k
    def flow(X,N):
        q=X/k; v=q-cw; r=np.linalg.norm(v,axis=1,keepdims=True); u=ss(.040,.092,q[:,2])*ss(.082,.030,np.abs(q[:,0])); sd=ss(.034,.070,np.abs(q[:,0]))*ss(.100,.040,q[:,2]); f=ss(.095,.020,q[:,1]); pre=ss(.012,-.030,v[:,1])                                    # u: on top, sd: at the side, pre: in front of the whorl
        rad=v/np.maximum(r,.010); w=np.stack([-sweep*np.ones(len(X)),-np.full(len(X),ahead),np.zeros(len(X))],1)
        if part is not None: w[:,0]=np.tanh((q[:,0]-part[0])/.006)*part[1]
        t=rad*(1-back*pre*(.35+.65*u))[:,None]+w*(u*(.35+.65*pre))[:,None]*1.1+np.array([0,.34+.55*back,-1.05])*sd[:,None]; t[:,2]-=.55*(1-u)*ss(.02,.06,r[:,0]); t+=np.cross(np.tile([0,0,1.],(len(X),1)),v)/np.maximum(r,.012)*.9*whorl_*np.exp(-(r/.024)**2); t-=N*(t*N).sum(1,keepdims=True); return un(t)
    H.flow=flow; hz=q[:,2]-.020*ss(.055,.020,np.abs(q[:,0]))*ss(.12,.16,q[:,1])+.35*np.maximum(0,.055-np.abs(q[:,0]))*ss(.10,.03,q[:,1])                                   # how high on the head
    L=np.exp(np.interp(smooth_(hz),[-.075,-.030,.012,.040,.062,.080,.096],np.log([nape,.55*nape+.45*sides,.80*sides,sides,sides**.68*top**.32,sides**.25*top**.75,top]))); up=ss(.046,.090,hz); fr=ss(.066,.016,q[:,1])*up; edge=np.interp(d,[-.002,.004,.012,.026],[.34,.55,.82,1.]); L*=edge; cr=cells(P,.0095,3)*.65+cells(P,.022,4)*.55; L*=np.clip(1+.13*cr[:,0]+g.normal(0,.10,n)-.45*(g.random(n)<.16)*g.random(n),.35,1.5)
    a0=(lift*up+side_lift*(1-up))*np.interp(d,[0,.02],[.75,1.])+front_up*fr+.35*np.exp(-(np.linalg.norm(q-cw,axis=1)/.022)**2); a0=np.clip(a0*(1+.20*cr[:,1]+g.normal(0,.14,n)),.05,1.35); yaw=mess*(cr[:,2]+.6*g.normal(0,1,n)); dep=np.clip(g.random(n)**.8+.10*cr[:,3],0,1.15)
    X=np.zeros((n,m,3)); X[:,0]=P-N*.0004; x=X[:,0].copy(); Nn=N.copy(); ds=(L/(m-1))[:,None]*k; curl=g.normal(0,1,(n,3))
    for i in range(1,m):
        s=i/(m-1); t=flow(x,Nn); b=np.cross(Nn,t); t=un(t+b*np.tan(np.clip(yaw*(.6+.8*s),-1,1))[:,None]); a=a0*(1-s)**1.1-.34*s*np.clip(L/.05,0,1.3); v=np.cos(a)[:,None]*t+np.sin(a)[:,None]*Nn; v[:,2]-=.40*s*np.clip(L/.05,0,1.5)*(1-.6*fr); v+=curl*.05*np.sin(6*s+curl[:,:1]*2); x=x+ds*un(v); p,Nn,h_=H.skin(x); hm=.0004+vol*dep*np.minimum(1,s*1.6)*np.clip(L/.045,.05,1.3)*(.40+.60*up); x=x+Nn*np.maximum(0,hm-h_)[:,None]; X[:,i]=x
    X=smooth(X,2); X[:,0]=P-N*.0004; X,j,c1=locks(X,g,tiny[0]*k,tiny[1]); X,j2,c2=locks(X,g,lock[0]*k,lock[1]*(.35+.65*long_)); sw=np.linspace(0,1,m)[None,:,None]
    if wave: ph=(j2*2.399%6.283)[:,None]; b=un(np.cross(X[:,-1]-X[:,0],N)); X+=b[:,None]*(wave*np.sin(ph+sw[...,0]*(L[:,None]/.022*k))*sw[...,0]**.8*np.clip(L[:,None]/.05,.2,1.2))[...,None]+N[:,None]*(wave*.6*(1+np.cos(ph+sw[...,0]*(L[:,None]/.022*k)))*sw[...,0]*(1-.4*sw[...,0]))[...,None]
    w=g.random(n)<.030; X[w]+=(np.linspace(0,1,m)[None,:,None]**1.4)*(N[w]*g.uniform(.08,.34,w.sum())[:,None]*L[w][:,None]+g.normal(0,.13,(w.sum(),3))*L[w][:,None])[:,None]; X=clear(H,X,m,.0005)
    print(f'   short hair {n} hairs, {c1} strands, {c2} locks, length {np.quantile(L,[.05,.5,.95]).round(3)}'); shade=np.random.default_rng(9).normal(0,1.,c2)[j2]+np.random.default_rng(8).normal(0,.7,c1)[j]+.9*(.5-dep)-.7*ss(.6,.95,g.random(n))-.7*(1-ss(0,.012,d)); return [(X+H.m,shade,1.,np.interp(d,[0,.010],[.62,1.]))]
def smooth_(x): return x
def baby(H,n=2600,length=(.007,.030),flow=None):
    """the finest hairs at the hairline and in front of it: short, half as thick, each a little its own way"""
    g=H.g; n=int(n*3.0); flow=flow or H.flow; i,b=H.some(n*22,~H.isear); P=(H.V[H.T[i]]*b[...,None]).sum(1); d=H.inside(P); q=P/H.k; a_=np.degrees(np.arctan2(np.abs(q[:,0]),-(q[:,1]-.090))); wide=np.interp(a_,[36,52,66,86,100,120,180],[1.,1.4,1.7,1.5,.6,1.3,1.5]); e=d/wide; k=np.nonzero((e>-.0065)&(e<.012)&(g.random(len(P))<np.exp(-((e-.0020)/np.where(e<.002,.0036,.0055))**2)))[0][:n]; P=P[k]; e=e[k]; _,N,_=H.skin(P); n=len(P); into=H.inward(P); t=flow(P,N) if flow else into; t=un(t+.35*into); hl=g.random(n)**1.7; L=(length[0]+(length[1]-length[0])*hl)*np.interp(e,[-.006,.0,.006],[.45,.8,1.1]); m=10; X=np.zeros((n,m,3)); X[:,0]=P; x=P.copy(); y=g.normal(0,.34,n)+.30*cells(P,.006,6)[:,0]; bn=np.cross(N,t); t=un(t+bn*y[:,None]); up=np.where(g.random(n)<.14,g.uniform(.4,.9,n),g.uniform(.08,.34,n)); cu=g.normal(0,.42,(n,3))+.5*cells(P,.008,7)[:,:3]*.6
    for i in range(1,m): s=i/(m-1); x=x+un(t+N*(up*(1-1.3*s))[:,None]+cu*s*.6)*(L/(m-1))[:,None]; p,nn,h=H.skin(x); x=x+nn*np.maximum(0,.0003+.0010*s-h)[:,None]; X[:,i]=x
    return X+H.m
def tied(H,n=78000,tie=(0.,.182,.048),slack=.006,style='bun',size=.027,tail=.24,loose=340,wisps=16,lock=(.0070,.50),tiny=(.0020,.70),part=None,m=44,messy=1.,soft=(-.0025,.0125),bundle=.015,fly=1.,crown=0.,lift=.016,frame=(),pale=.8):
    """long hair drawn together at the back of the head. tie: place of the knot, slack: how loosely it lies on the head, style: bun, tail or braid, size: radius of the bun, tail: length of the tail, loose: hairs that escaped, in so many wisps, bundle: width of the strands that run to the knot, fly: how many short broken hairs stand off
    crown: metres that the hair is raised at the back of the crown, lift: after how many metres from the hairline it has its full height (small: it rises at once, not combed flat),
    frame: strands that have come out in front and frame the face: (side 1 left -1 right, angle from the front, length in metres, hairs, how much it waves), pale: how much lighter the first centimetre at the hairline is (.8: so light that thin hair cannot be told from the skin)"""
    g,k=H.g,H.k; P,N,d=H.roots(n,soft); n=len(P); T=np.array(tie)*k; p0,nt,_=H.skin(T[None]); out=un(nt[0]*.86+np.array([0,.25,.18])); T=p0[0]+out*.013; ax=out; e1=un(np.cross(ax,[1.,0,0])); e1=e1 if e1[2]>0 else -e1; e2=np.cross(ax,e1); rk=.0088
    v=P-T; v=v-ax*(v@ax)[:,None]; ang=np.arctan2(v@e2,v@e1); dist=np.linalg.norm(P-T,axis=1); rad=rk*np.sqrt(np.clip(.10+.90*(dist/dist.max())*g.uniform(.75,1.15,n),0,1)); ang2=ang+g.normal(0,.10,n); G_=T+(np.cos(ang2)*rad)[:,None]*e1+(np.sin(ang2)*rad)[:,None]*e2-ax*.002
    # bundles: long strands side by side, each round on top, with a valley to the next one; they are told by the direction in which a hair lies from the knot, and wander a little
    cc=cells(P,.013,3); ua=ang*np.clip(.055+.25*dist,.03,.085)*k/(bundle*k)+.22*np.sin(dist*46+ang*3)+.12*np.sin(dist*110+ang*7); bi=np.floor(ua).astype(int); fr_=ua-bi-.5; rb=np.random.default_rng(12).normal(0,1,(4001,4))[(bi*37+(dist/.062).astype(int)*0)%4001]; lobe=np.sqrt(np.clip(1-(2*np.abs(fr_))**2.4,0,1)); dep=g.random(n)**.7
    def lead(X,nn):
        to=T-X; t=to-nn*(to*nn).sum(1,keepdims=True); return un(t)
    H.flow=lead; m1=30; X=np.zeros((n,m1,3)); X[:,0]=P-N*.0004; x=P.copy(); nn=N.copy(); gone=np.zeros(n); q0=P/k; into=H.inward(P)*ss(.030,.004,d)[:,None]; sgn=None
    if part is not None: sgn=np.tanh((q0[:,0]-part[0])/.0025)*part[1]*ss(.125,.060,q0[:,1])*ss(.050,.075,q0[:,2])*ss(.062,.012,np.abs(q0[:,0]-part[0]))
    for i in range(1,m1):
        s=i/(m1-1); to=G_-x; r=np.linalg.norm(to,axis=1,keepdims=True); st=r/(m1-i)*min(1.,.45+.10*i); t=to-nn*(to*nn).sum(1,keepdims=True)*(1-s**3); t=un(t); b=np.cross(nn,t); wig=.05*rb[:,0]*math.sin(math.pi*min(s*1.2,1))+.055*messy*cc[:,0]*math.sin(math.pi*min(s*1.5,1)); t=un(t+b*wig[:,None]+into*(.55*(1-s)**5)); q_=x/k; t=un(t+np.array([0,.0,1.7])*(ss(.018,-.002,q_[:,2])*ss(.110,.088,q_[:,1])*ss(.040,.056,np.abs(q_[:,0]))*ss(1.02,.55,s))[:,None])          # over the ear, not across it
        if sgn is not None: t=un(t+np.stack([sgn*1.15*(1-s)**3,0*sgn,0*sgn],1)); t=un(t-nn*np.minimum((t*nn).sum(1,keepdims=True),0))
        x=x+t*st*(1+.22*(1-s)); gone+=st[:,0]; p,nn,h_=H.skin(x); rise=1-np.exp(-gone/(lift*k)); hm=.0009+(crown*rise*np.exp(-((p[:,1]/k-.125)/.055)**2-((p[:,2]/k-.085)/.045)**2)*(.35+.65*dep) if crown else 0.)+(slack*(1+.45*ss(.04,.10,p[:,2]/k))*rise*(.22+.78*dep)*(.58+.50*lobe)*(1+.20*rb[:,1])+.0012*s); near_=ss(.040,.010,np.linalg.norm(x-T,axis=1)); x=x+nn*(np.where(h_<hm,hm-h_,(hm-h_)*.85*ss(1.,.85,s))*(1-near_))[:,None]; X[:,i]=x
    X[:,-1]=G_; X=smooth(X,2); X[:,0]=P-N*.0004; X=clear(H,X,m1-4); X,j,c1=locks(X,g,tiny[0]*k,tiny[1],ends=.6); X,j2,c2=locks(X,g,lock[0]*k,lock[1]*.8,ends=.30); X=clear(H,X,m1-4); top_=ss(.03,.09,q0[:,2]); shade=np.random.default_rng(9).normal(0,.75,c2)[j2]+np.random.default_rng(8).normal(0,.7,c1)[j]+.35*rb[:,2]+1.0*(.5-dep)-.45*top_+.45*(1-lobe)-.7*ss(.6,.95,g.random(n))-pale*(1-ss(0,.014,d)); X[:,-1]=G_; parts=[]; thick=np.interp(d,[-.002,.012],[.55,1.])
    m2=m-m1+(26 if style=='bun' else 14); s=np.linspace(0,1,m2+1)[1:]; a_=np.arctan2((G_-T)@e2,(G_-T)@e1); rr_=np.linalg.norm(G_-T,axis=1)/rk; parts.append((X+H.m,shade,1.,thick)); n1=n; j=g.choice(n,min(n,26000 if style=='bun' else 30000),replace=False); n=len(j); G_,a_,rr_,shade2=G_[j],a_[j],rr_[j],shade[j]; X=np.stack([G_-ax*.006,G_],1); m1=2; dep=dep[j]          # the knot, the tail and the bun are made of hairs of their own, which begin inside the knot
    if style=='bun':                                                                       # three strands that wind round the tie, each its own way
        w=g.integers(0,3,n); Y=np.zeros((n,m2,3)); cut_=g.uniform(.72,1.,n); da=g.normal(0,.35,n); 
        for q,(R,th0,turns,tilt,bw,hgt) in enumerate(((.62,.4,1.45,.18,.40,.55),(.74,2.5,-1.30,-.22,.36,.20),(.42,4.4,1.70,.10,.40,.95))):
            i=w==q; u=th0+2*np.pi*turns*s*1.; R_=size*R*k*(.55+.45*ss(0,.22,s))*(1-.12*ss(.7,1.,s))*(1+.10*messy*np.sin(u*1.7+q*2)+.05*messy*np.sin(u*4.3+q)); c=T+(np.cos(u)*R_)[:,None]*e1+(np.sin(u)*R_)[:,None]*e2+ax*((.004+size*hgt*.75*ss(0,.35,s)-size*.35*ss(.7,1,s)+size*tilt*np.sin(u+1.))*k)[:,None]; tg=un(np.gradient(c,axis=0)); r_=un(c-T-ax*((c-T)@ax)[:,None]); b_=np.cross(tg,r_); br=size*bw*k*(.45+.55*ss(0,.25,s))*(1-.55*ss(.80,1.,s)); tw=(a_[i]+da[i])[:,None]+(1.6+q)*s[None]; rh=np.sqrt(np.clip(rr_[i],.02,1))[:,None]*br[None]; rh=rh*(1+.13*np.sin(3*tw+q)+.09*np.sin(5*tw+2.)); Y[i]=c[None]+(np.cos(tw)*rh)[...,None]*r_[None]+(np.sin(tw)*rh)[...,None]*b_[None]
        wob=g.normal(0,1,(n,3)); Y+=(np.sin(s[None,:,None]*9+wob[:,None]*3)*wob[:,None])*.0007*messy; e=np.maximum(6,(cut_*m2).astype(int)); Z=np.concatenate([X,Y],1); parts.append((Z+H.m,shade2,m1+e,1.35)); esc=g.choice(n,int(300*messy),replace=False); mm=9; q0_=Y[esc,np.minimum(e[esc]-1,m2-1)]; dd=un(un(q0_-T-ax*.012)+g.normal(0,.45,(len(esc),3))); l_=g.uniform(.010,.040,len(esc)); sh=np.linspace(0,1,mm)[None,:,None]; cr_=g.normal(0,.6,(len(esc),3)); E_=q0_[:,None]+(dd[:,None]*sh+np.cross(dd,cr_)[:,None]*sh**2+np.array([0,0,-.5])*sh**2)*l_[:,None,None]; parts.append((E_+H.m,shade2[esc],1.,.7))
    else:
        L=tail*np.where(g.random(n)<.45,g.uniform(.45,.88,n),g.uniform(.74,1.03,n)); Y=np.zeros((n,m2,3)); c=np.zeros((m2,3)); x=T.copy(); v=un(ax+np.array([0,0,.25])); 
        for i in range(m2): v=un(v+np.array([0,-.10,-1.])*.30*(1.2-s[i])); x=x+v*tail/m2; q_,nq,hq=H.skin(x[None]); x=x+nq[0]*max(0,.016-hq[0]) if hq[0]>-.02 and np.linalg.norm(x-q_[0])<.05 else x; c[i]=x
        c=np.concatenate([T[None],c]); uu=np.linspace(0,1,m2+1); c=c+(np.array([1.,0,0])*(.0075*np.sin(uu*5.2+.6)*uu**.7)[:,None]+ax*(.0045*np.sin(uu*4.1+1.9)*uu)[:,None])*(1. if style=='tail' else .35); tg=un(np.gradient(c,axis=0)); r_=un(np.cross(tg,[1.,0,0])); b_=np.cross(tg,r_); u0=np.linspace(0,1,m2+1); br=np.interp(u0,[0,.07,.25,.55,.8,1.],[.0085,.0120,.0180,.0175,.0120,.0045])*k; tw=a_[:,None]+g.normal(0,.22,n)[:,None]*u0+(.45*np.sin(u0*4)+.9*u0)[None]; rh=np.sqrt(np.clip(rr_,.02,1))[:,None]*br[None]; sl=np.floor((a_+np.pi)/(2*np.pi)*8.999).astype(int)+9*(rr_>.5); rs=np.random.default_rng(21).normal(0,1,(18,4))[sl]; rh=rh*(1+.16*np.sin(3*tw+1.)+.10*np.sin(7*tw)); sd_=(rs[:,:1]*.0050*np.sin(np.pi*(1.5+.35*rs[:,2:3])*u0+rs[:,1:2]*2)+rs[:,1:2]*.0055*u0**2+cells_(n,g)*.0016*np.sin(np.pi*2.2*u0+rs[:,3:4]*3))*k*ss(.05,.4,u0); ot=(rs[:,2:3]*.0030*np.sin(np.pi*1.3*u0+rs[:,3:]*2)+np.abs(rs[:,3:])*.0040*u0**2)*k*ss(.05,.4,u0); Y=c[None]+(np.cos(tw)*rh+ot)[...,None]*r_[None]+(np.sin(tw)*rh*1.12+sd_)[...,None]*b_[None]; Y=Y[:,1:]; e=np.maximum(4,(L/tail*m2).astype(int)); e=np.minimum(e,m2)
        if style=='braid':                                                               # three strands that cross in turn, the end hangs loose
            u=np.linspace(0,1,m2+1)[1:]; w=np.floor((a_+np.pi)/(2*np.pi)*2.9999).astype(int); br=np.interp(u,[0,.10,.4,.84,.88,.94,1.],[.0085,.0098,.0100,.0078,.0040,.0085,.0040])*k; A_=np.interp(u,[0,.08,.4,.84,.88,1],[.002,.0105,.0110,.0080,.0008,.0002])*k; ph=2*np.pi*(u*tail/.074)[None]+2*np.pi*w[:,None]/3; la=np.sin(ph)*A_; de=np.sin(2*ph)*A_*.52; tw=a_[:,None]*3+g.normal(0,.3,n)[:,None]+1.2*u[None]; rh=np.sqrt(np.clip(rr_,.02,1))[:,None]*br[None]*.92; Y=c[None,1:]+(la+np.cos(tw)*rh)[...,None]*b_[None,1:]+(de+np.sin(tw)*rh*.86)[...,None]*r_[None,1:]; stray=g.random(n)<.05; Y[stray]+=(g.normal(0,1,(stray.sum(),1,3))*.0045*np.sin(np.pi*np.minimum(u*1.0,1))[None,:,None])
        parts.append((np.concatenate([X,Y],1)+H.m,shade2,m1+e,1.35))
    # short broken hairs that stand off everywhere, most of them where the hair is drawn tight
    X=parts[0][0]-H.m; m1=X.shape[1]; n=n1; nf=int(900*fly*(.6+.4*messy)); j=g.choice(n,nf); a0=g.integers(1,m1-4,nf); x=X[j,a0].copy(); t=un(X[j,a0+1]-X[j,a0]); _,nn,_=H.skin(x); mm=10; l_=g.uniform(.014,.055,nf); up=np.where(g.random(nf)<.25,g.uniform(.45,.95,nf),g.uniform(.10,.42,nf)); cu=g.normal(0,.55,(nf,3)); F=np.zeros((nf,mm,3)); F[:,0]=x
    for i in range(1,mm): s_=i/(mm-1); x=x+un(t+nn*(up*(1-1.2*s_))[:,None]+cu*s_*.8+np.array([0,0,-.25])*s_)*(l_/(mm-1))[:,None]; F[:,i]=x
    parts.append((F+H.m,shade[j]-.4,1.,.62))
    # wisps that came loose at the temples and the neck
    i,b=H.some(60000,~H.isear); Q=(H.V[H.T[i]]*b[...,None]).sum(1); dq=H.inside(Q); an=np.degrees(np.arctan2(np.abs(Q[:,0]),-(Q[:,1]/k-.09)*k)); tm=np.nonzero((dq>.001)&(dq<.010)&(((an>48)&(an<74)&(Q[:,2]>-.004))|(an>126)))[0]; cs=Q[g.choice(tm,wisps)]; W=[]
    for c0 in cs:
        nw=max(4,int(loose/wisps*g.uniform(.4,1.6))); r0=c0+g.normal(0,.0026,(nw,3)); p,nq,_=H.skin(r0); r0=p; front=c0[1]<.08*k; l_=(g.uniform(.050,.125) if front else g.uniform(.03,.07))*g.uniform(.60,1.05,nw); mm=16; x=r0.copy(); v=un(nq*.50+np.array([0,.40 if front else .1,-.40])+g.normal(0,.10,(nw,3))); Xw=np.zeros((nw,mm,3)); Xw[:,0]=x; ph=g.uniform(0,6.28)+g.normal(0,.25,nw); am=g.uniform(.10,.32); fr=g.uniform(4,9); sx=np.sign(c0[0])
        for a in range(1,mm): s_=a/(mm-1); v=un(v+np.array([0,0,-.34])+np.stack([sx*np.sin(ph+fr*s_)*am,np.cos(ph+fr*s_)*am,0*ph],1)+g.normal(0,.03,(nw,3))); x=x+v*(l_/(mm-1))[:,None]; p,nq,h_=H.skin(x); x=x+nq*np.where(np.linalg.norm(x-p,axis=1)<.03,np.maximum(0,.0015-h_),0)[:,None]; Xw[:,a]=x
        W.append(smooth(Xw,2))
    parts.append((np.concatenate(W)+H.m,g.normal(-.3,.4,sum(len(w) for w in W)),1.,.75))
    for sx,ang_,len_,nw,wav in frame:                                                  # long strands that hang beside the face: out of the hairline, a small bow outwards, then down, close to the cheek but not on it
        a_=np.where(Q[:,0]*sx>0,an,999.); c_=np.nonzero((np.abs(a_-ang_)<5)&(dq>.0015)&(dq<.009))[0]
        if not len(c_): continue
        c0=Q[g.choice(c_)]; r0=c0+g.normal(0,1,(nw,3))*[.0035,.0045,.0035]; p,nq,_=H.skin(r0); r0=p-nq*.0003; mm=26; l_=len_*k*np.clip(1.04-np.abs(g.normal(0,.16,nw))-.35*(g.random(nw)<.18)*g.random(nw),.35,1.06); x=r0.copy(); n0=nq.mean(0); v=un(nq*.20+np.array([0,-.16,.06])+g.normal(0,.06,(nw,3))); Xw=np.zeros((nw,mm,3)); Xw[:,0]=x; ph=g.uniform(0,6.28); sub=g.integers(0,4,nw); ph=ph+np.array([0,.5,-.45,.9])[sub]+g.normal(0,.12,nw); mid_=np.array([[0,0],[.0016,.0010],[-.0014,.0016],[.0006,-.0022]])[sub]*(1+0*sx)
        for a in range(1,mm):
            s_=a/(mm-1); pull=.20+.30*min(1.,s_*2.2); v=un(v+np.array([-sx*.10*ss(.12,.5,s_),.10*ss(.10,.35,s_)*ss(.6,.35,s_),-pull])+np.stack([sx*np.sin(ph+5.2*s_)*.13*wav,np.cos(ph+5.2*s_)*.15*wav,0*ph],1)*ss(.12,.45,s_)+g.normal(0,.018,(nw,3))); x=x+v*(l_/(mm-1))[:,None]; p,nq,h_=H.skin(x); x=x+nq*np.where(np.linalg.norm(x-p,axis=1)<.03,np.maximum(0,.0022+.0030*ss(0,.4,s_)-h_),0)[:,None]; Xw[:,a]=x
        Xw=smooth(Xw,6); t_=np.linspace(0,1,mm); cen=Xw.mean(0); off=Xw-cen; Xw=cen+off*(1-.55*ss(.15,.55,t_))[None,:,None]; Xw[:,:,1]+=mid_[:,:1]*ss(.1,.5,t_); Xw[:,:,0]+=mid_[:,1:]*ss(.1,.5,t_); parts.append((Xw+H.m,g.normal(0,.35,nw)+np.array([0,.35,-.3,.15])[sub],1.,.95))
    print(f'   tied hair {n} hairs, {c1} strands, {c2} locks, {len(cs)} wisps, knot at {(T/k).round(3)}'); return parts
def lashes(card,eye_c,n=(135,70),length=(.0098,.0056),seed=3):
    """lashes one by one, from the edge of the lid as the card of MakeHuman tells it. eye_c: centres of both eyeballs"""
    g=np.random.default_rng(seed); V=cov(card); out=[]
    for c in eye_c:
        q=V[np.linalg.norm(V-c,axis=1)<.034]-c; r=np.linalg.norm(q,axis=1); a=np.arctan2(q[:,2],q[:,0]); zm=np.median(q[r<np.quantile(r,.35)][:,2])
        for up,cnt,L in((True,n[0],length[0]),(False,n[1],length[1])):
            k=(q[:,2]>zm) if up else (q[:,2]<zm); Q,rr=q[k],r[k]; b=np.linspace(Q[:,0].min()+.0012,Q[:,0].max()-.0012,15); R=[]
            for i in range(14):
                j=(Q[:,0]>=b[i])&(Q[:,0]<=b[i+1])
                if j.sum()>1: R.append(Q[j][np.argsort(rr[j])[:2]].mean(0))
            R=np.array(R); 
            if len(R)<5: continue
            o=np.argsort(R[:,0]); R=R[o]; f=[np.polyfit(R[:,0],R[:,i],4) for i in(1,2)]; u=g.uniform(0,1,cnt)*.98+.01; x=R[0,0]+(R[-1,0]-R[0,0])*u; P=np.stack([x,np.polyval(f[0],x),np.polyval(f[1],x)],1); P+=g.normal(0,1,(cnt,3))*[.0001,.00025,.00022]; outw=np.sign(c[0]); w=(x-R[:,0].mean())/np.ptp(R[:,0])*2; d=un(np.stack([w*.55,np.full(cnt,-1.),np.full(cnt,.10 if up else -.42)],1)+g.normal(0,.07,(cnt,3))); lift=np.array([0,0,1.]) if up else np.array([0,-.1,-.55]); l=L*g.uniform(.55,1.08,cnt)*np.interp(w*outw,[-1,-.5,.3,1.],[.50,.82,1.,.86]); s=np.linspace(0,1,8)[None,:,None]; tent=g.normal(0,.10,(cnt,1,3))*s**2; X=P[:,None]+(d[:,None]*(s-.18*s**2)+lift*(-.10*s+.62*s**2 if up else .30*s**2)+tent)*l[:,None,None]; out.append((X+c,up))
    return out
def grow(name,parts,mat,C,r0=.000047,r1=.000016):
    """all parts of a head of hair as one object. parts: (points, shade of the lock, how many points of each hair count (1.: all), how thick against the others (may be left out))"""
    P=[];N=[];R=[];L=[];S=[]
    for X,sh,e,*th in parts: n,m,_=X.shape; e=np.full(n,m) if np.ndim(e)==0 else np.minimum(np.asarray(e,int),m); k=np.arange(m)[None]<e[:,None]; s=np.clip(np.arange(m)[None]/np.maximum(e[:,None]-1,1),0,1); sh=np.broadcast_to(np.asarray(sh,float),n); P.append(X[k]); N.append(e); R.append(((r0+(r1-r0)*s**1.6)*np.broadcast_to(np.asarray(th[0] if th else 1.,float),n)[:,None])[k]); L.append((sh[:,None]+.9*np.exp(-s/.12)-1.1*s**1.3)[k]); S.append(sh)          # darker at the root, lighter towards the tip
    P,N,R,L,S=[np.concatenate(q) for q in(P,N,R,L,S)]; c=bpy.data.hair_curves.new(name); c.add_curves(N.tolist()); c.position_data.foreach_set('vector',P.astype(np.float32).ravel()); a=c.attributes.get('radius') or c.attributes.new('radius','FLOAT','POINT'); a.data.foreach_set('value',R.astype(np.float32)); a=c.attributes.new('lock','FLOAT','POINT'); a.data.foreach_set('value',L.astype(np.float32)); a=c.attributes.new('shade','FLOAT','CURVE'); a.data.foreach_set('value',S.astype(np.float32)); c.materials.append(mat); o=bpy.data.objects.new(name,c); C.objects.link(o); return o
def hair_look(name,mel,red,grey=0.):
    """mel: pigment (0 white .25 light blond .4 dark blond .55 brown .75 dark brown .95 black), red: share of red pigment, grey: share of white hairs"""
    m=hair_mat(name,mel,red,grey=grey,var=.30); f=float(np.interp(mel,[.40,.60,.75,.95],[1.,.93,.86,.85]))
    for q in m.node_tree.nodes:                                                          # dark hair in Blender a little lighter than its number says, so that it looks like the one in the game; the number itself stays readable for figure_dump.py
        if q.type=='MATH' and q.operation=='ADD' and q.inputs[1].links and not q.inputs[0].links and abs(q.inputs[0].default_value-.70)<1e-4: q.inputs[0].default_value*=f; z=q.inputs[1].links[0].from_node; z.inputs[1].default_value*=f if not z.inputs[1].links else 1.
    locks_shade(m,.14)
    for q in m.node_tree.nodes:                                                          # white hair is a warm ivory, not blue
        if q.type=='BSDF_HAIR_PRINCIPLED' and q.parametrization=='COLOR': q.inputs['Color'].default_value=(.70,.655,.575,1)
    return m
def locks_shade(m,k): import locks as lk; lk.shade(m,k)
def beard(H,M,mous=None,chin=None,n=(1500,5200),side=1.,seed=3,low=1.):
    """moustache and beard, hair by hair. M: the places of the face (gp_skin.marks), mous, chin: length in metres"""
    g=np.random.default_rng(seed); k=H.k; mm=.001*k; (cu,cz),(wu,wz)=M['mouth'],M['wing']; i,b=H.some(420000,~H.isear); P=(H.V[H.T[i]]*b[...,None]).sum(1); u=np.arctan2(P[:,0],-(P[:,1]-.090*k))*.09; z=P[:,2]; a=np.abs(u); out=[]; low_=low; up,low=M['up'],M['low']
    if mous:
        top=np.interp(a,[0,3*mm,wu*.8,cu+2*mm,cu+9*mm],[wz-3.5*mm,wz-2.*mm,wz-3.5*mm,cz+9*mm,cz+1*mm]); bot=np.interp(a,[0,cu*.5,cu,cu+9*mm],[up+.4*mm,up-1.0*mm,cz+.8*mm,cz-5*mm]); d=np.minimum(z-bot,top-z); w=ss(-.4*mm,2.*mm,d)*(a<cu+8*mm)*ss(cu+9*mm,cu+3*mm,a)*(1-.45*np.exp(-(a/(1.3*mm))**2)); out.append((np.nonzero(g.random(len(P))<w)[0][:n[0]],mous,True))
    if chin:
        cheek=np.interp(a,[0,cu,cu+8*mm,.060*k,.092*k],[low-1.5*mm,cz-2*mm,cz-1*mm,cz+16*mm,.012]); d=np.minimum(cheek-z,z-(M['chin']-20*low_*mm)); w=ss(-1*mm,7*mm,d)*ss(.112*k,.100*k,a)*(1-.8*ss(5*mm,2*mm,np.abs(a-cu*.55))*(z>low-9*mm)*(z<low)); out.append((np.nonzero(g.random(len(P))<w)[0][:n[1]],chin,False))
    R=[]
    for j,L,mo in out:
        Q=P[j]; N=H.skin(Q)[1]; n_=len(j); s_=np.sign(u[j]); f=np.clip(a[j]/cu,0,1.4); t=np.stack([s_*(.25+.95*f),np.full(n_,-.10),np.full(n_,-1.)],1) if mo else np.stack([s_*.10,np.full(n_,-.12),np.full(n_,-1.)],1); t+=g.normal(0,.16,(n_,3)); t=un(t-N*(t*N).sum(1,keepdims=True)); l=L*np.clip(g.normal(1,.17,n_),.5,1.4)*(np.interp(f,[0,.6,1.2],[.72,1.,1.15]) if mo else np.interp(z[j],[M['chin'],cz,0],[1.15,.9,.40])); rise=g.uniform(.30,.75,n_)*(1. if mo else .85); m=9; X=np.zeros((n_,m,3)); X[:,0]=Q-N*.0004; x=X[:,0].copy(); cu_=g.normal(0,.30,(n_,3))
        for q in range(1,m): s=q/(m-1); v=t+N*(rise*(1-s)**1.1-.22*s)[:,None]+cu_*s*.8+np.array([0,0,-.25*s]); x=x+un(v)*(l/(m-1))[:,None]; p,nn,h=H.skin(x); x=x+nn*np.maximum(0,.0004+.0012*s-h)[:,None]; X[:,q]=x
        R.append(locks(X,g,.0032*k,.42)[0])
    X=np.concatenate(R); print('   beard',[len(r) for r in R],'hairs'); return X+H.m
# ---- eyebrows, the way brows.py draws them ----
def on(T,P,h=0.):
    """the nearest points of the skin, h metres above it, and the direction away from it"""
    q=[T.find_nearest(Vector(p)) for p in P]; X=np.array([k[0] for k in q]); N=np.array([k[1] for k in q]); return X+N*np.reshape(h,(-1,1)),N
def brow(R,T,side,up,W,L,longer,n,g,tail=0.):
    """R: roots of the old eyebrow, side: away from the nose"""
    c=R.mean(0); nn=un(on(T,R[::5])[1].mean(0)); a=un(side-nn*(side@nn)); t=(R-c)@a; q0,q1=np.quantile(t,[.01,.99]); b=np.linspace(q0,q1,13); M=[]; S=[]
    for i in range(12):
        k=(t>=b[i])&(t<=b[i+1])
        if k.sum()>=3: M.append(np.median(R[k],0)); S.append((b[i]+b[i+1])/2)
    S,M=np.array(S),np.array(M); s=np.linspace(q0-.0012,q1+.0025,80); C=np.stack([np.polyval(np.polyfit(S,M[:,i],3),s) for i in range(3)],1); C,N=on(T,C); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; ln=l[-1]; u=l/ln; at=lambda A,x:np.stack([np.interp(x,u,A[:,i]) for i in range(3)],1)
    for _ in range(6): N=un(np.concatenate([N[:1],(N[:-2]+2*N[1:-1]+N[2:])/4,N[-1:]]))
    Tn=un(np.gradient(C,axis=0)); Tn=un(Tn-N*(Tn*N).sum(1,keepdims=True)); Bn=np.cross(N,Tn); Bn*=np.sign((Bn@up).mean())
    x=[]
    while len(x)<n:          # thinner at the nose, full in the middle, running out at the temple
        v=g.random(); p=np.interp(v,[0,.05,.14,.26,.6,.84,1],[.07,.24,.66,1,1,.62+.30*tail,.12+.55*tail])
        if g.random()<p: x.append(v)
    x=np.array(x); w=np.interp(x,[0,.10,.26,.50,.74,.90,1],[.62,.84,1,.90,.58,.32,.14])*W*1e-3; v=np.clip(g.normal(-.08,.48,n),-1.0,1.35); st_=g.random(n)<.05; v=np.where(st_,v*1.5,v); P,_=on(T,at(C,x)+at(Bn,x)*(v*w)[:,None])
    # direction: up at the nose, from below and above towards the middle, then along
    k1,k2=np.interp(x,[0,.07,.26],[1,.8,0]),np.interp(x,[.55,.9],[0,1]); cell=np.floor(x*26).astype(int)*7+np.floor((v+1.2)*2.2).astype(int); lean=g.normal(0,9,cell.max()+1)[cell]; al=(1-k2)*(26-27*v)+k2*(4-15*v); al=al*(1-k1)+k1*(76-8*v); al=np.radians(al+lean+g.normal(0,6,n))
    Lh=np.interp(x,[0,.10,.3,.65,.88,1],[.55,.80,1,.95,.70,.45])*L*1e-3*np.interp(np.abs(v),[.4,1.2],[1.,.62])*np.clip(g.normal(1,.15,n),.6,1.4)*np.where(v>.4,.86,1.)*np.where(g.random(n)<longer,1.45,1.); m=9; X=np.zeros((n,m,3)); X[:,0]=P; hi=g.uniform(.5,1.25,n)*1e-3; bend=np.radians(g.normal(0,7,n)); q=P.copy(); y=x.copy()
    for i in range(1,m):
        f=i/(m-1); a_=al*(1-.40*f)+bend*f; tt,bb=at(Tn,y),at(Bn,y); d=np.cos(a_)[:,None]*tt+np.sin(a_)[:,None]*bb; q=q+d*(Lh/(m-1))[:,None]; y=np.clip(y+np.cos(a_)*Lh/(m-1)/ln,0,1); q,_=on(T,q); X[:,i]=on(T,q,(.00012+hi*np.sin(np.pi*min(f**.75,1.)*.86)))[0]
    X[:,0]=on(T,P,-.0002)[0]; print('   length of the brow mm',round(ln*1000,1),'height mm',round(2*W,1),'hairs',n); return X
def brows(roots,full,m,wide,long_,longer=.02,n=560,seed=7,arch=.72,tilt=.07,span=46.,start=None,tail=0.):
    """roots: where the eyebrow of MakeHuman has hairs; wide: half height in mm at the thickest place, long_: length of a hair in mm; span mm at most, but with start (mm from the middle of the face to the inner end) exactly span: a real brow begins above the inner corner of the eye (12 to 15) and ends beyond the outer one (52 to 58), the hairs of MakeHuman do not reach so far; tail: 1 full to its end, 0 runs out early"""
    g=np.random.default_rng(seed); T=BVHTree.FromPolygons([tuple(p) for p in cov(full)],[tuple(p.vertices) for p in full.data.polygons]); X=[]
    for sg in(1,-1): r=roots[(roots[:,0]-m[0])*sg>0].copy(); ax=np.abs(r[:,0]-m[0]); k_=ax<=np.percentile(ax,86); r,ax=r[k_],ax[k_]; i0=np.percentile(ax,1); r[:,0]=m[0]+sg*np.where(np.ptp(ax)>span*.001,i0+(ax-i0)*span*.001/np.ptp(ax),ax) if start is None else m[0]+sg*(start+span*(ax-ax.min())/np.ptp(ax))*.001; r[:,2]=r[:,2].mean()+(r[:,2]-r[:,2].mean())*arch-tilt*(np.abs(r[:,0]-m[0])-np.abs(r[:,0]-m[0]).mean()); X.append(brow(r,T,np.array([1.,0,0])*sg,np.array([0,0,1.]),wide,long_,longer,n,g,**(dict(tail=tail) if tail else {})))
    return np.concatenate(X)
