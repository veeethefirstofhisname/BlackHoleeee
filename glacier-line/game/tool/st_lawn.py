"""the ground right before the player's feet: patches of mown grass, clover, daisies, trodden grass, and what lies on the floor of the forest (needles, twigs, cones, leaves, moss, wood sorrel).
Where they stand is said by cover.py; all have four materials of their own; that of the grass is the one of the meadow (blade) with brighter colours, so that the lawn has the mean colour of the painted ground.
bl.sh -P st_lawn.py -- make        lib/plants.blend gets the patches (collection green) and their materials; everything else in it stays as it is. Then: st_lawn.py inv, looks.py
st_lawn.py write                   game/pkg/plants_lawn_*, plants_sward_*, plants_litter_*.glm (venv python, no Blender)
st_lawn.py inv                     the list of the materials again; stops if one of the old ones has changed
st_lawn.py count X Y [...]         pieces and triangles around places (venv python)"""
import sys,os,math; sys.dont_write_bytecode=True; import numpy as np
B='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; H=os.path.dirname(os.path.abspath(__file__))+'/'
GRASS,GREEN,LITTER,WOOD=range(4); NAMES=('lawn_blade','lawn_green','lawn_litter','lawn_wood')
class Patch:
    """triangles of one patch. h: 0 at the foot of a blade, 1 at its tip; r: which colour of its material; m: material"""
    def __init__(s,seed): s.g=np.random.default_rng(seed); s.V=[]; s.F=[]; s.H=[]; s.R=[]; s.M=[]; s.n=0
    def put(s,v,f,h,r,m):
        v=np.asarray(v,float).reshape(-1,3); f=np.asarray(f,int).reshape(-1,3); k=len(v); s.V.append(v); s.F.append(f+s.n); s.H.append(np.broadcast_to(h,k).astype(float)); s.R.append(np.broadcast_to(r,k).astype(float)); s.M.append(np.full(len(f),m)); s.n+=k
    def out(s): return tuple(np.concatenate(a) for a in(s.V,s.F,s.H,s.R,s.M))
    def spots(s,n,rad,soft=.055):
        """places in a round patch: even inside, thinner and thinner towards the edge"""
        r=rad*np.sqrt(s.g.random(n)); a=s.g.uniform(0,2*np.pi,n); return np.stack([r*np.cos(a),r*np.sin(a)],1)+s.g.normal(0,soft,(n,2))
    def strips(s,foot,z0,L,az,t0,t1,w,rnd,cut=None,twist=.5,mat=GRASS,wide=(.78,1.,.72),frayed=.0,rise=1.):
        """many blades at once: a bow in the plane of its direction az, leaning t0 from upright at the foot and t0+t1 at the end. Whatever is higher than cut has been mown off: these blades end straight"""
        g=s.g; n=len(L); q=np.linspace(0,1,13); th=np.clip(t0[:,None]+t1[:,None]*q,0,np.pi*.62); d=L[:,None]/12; mid=(th[:,1:]+th[:,:-1])/2; zz=np.c_[np.zeros(n),np.cumsum(np.cos(mid)*d,1)]*rise; xx=np.c_[np.zeros(n),np.cumsum(np.sin(mid)*d,1)]
        end=np.ones(n); mown=np.zeros(n,bool)
        if cut is not None:
            over=zz>cut[:,None]; mown=over.any(1); end=np.where(mown,np.maximum(q[np.argmax(over,1)],.25),1.)
        lv=np.array([0,.5,1.]); tw=g.normal(0,twist,n); side=np.stack([-np.sin(az+tw),np.cos(az+tw)],1); P=np.zeros((n,3,2,3)); i=np.arange(n)
        for a,u in enumerate(lv):
            e=end*u*12; k=np.minimum(e.astype(int),11); f=e-k; z=zz[i,k]*(1-f)+zz[i,k+1]*f; x=xx[i,k]*(1-f)+xx[i,k+1]*f; ww=w*wide[a]*.5; c=foot+np.stack([np.cos(az),np.sin(az)],1)*x[:,None]
            if a==2: ww=np.where(mown,w*.40,.00012)
            fold=.10*w*(1 if a==1 else 0)
            for b,sg in enumerate((-1,1)): P[:,a,b,:2]=c+side*(sg*ww)[:,None]; P[:,a,b,2]=z0+z+(sg*g.normal(0,.0008,n) if a==2 else 0)+fold
        rn=np.repeat(rnd[:,None],3,1); br=mown&(g.random(n)<frayed); rn[br,2]=np.maximum(rn[br,2],g.uniform(.76,.90,br.sum()))                                          # some of the cut ends have dried
        hh=np.broadcast_to(np.array([.05,.55,1.]),(n,3)).copy(); hh[:,2]=np.where(mown,.85,1.); base=(np.arange(n)*6)[:,None]; F=np.concatenate([base+np.array([[0,1,3]]),base+np.array([[0,3,2]]),(base+np.array([[2,3,5]]))[mown],(base+np.array([[2,5,4]]))[mown],(base+np.array([[2,3,4]]))[~mown]])
        s.put(P.reshape(-1,3),F,np.repeat(hh.reshape(-1),2),np.repeat(rn.reshape(-1),2),mat)
    def turf(s,n,rad,tall=.050,mow=.058,w=.0023,dry=.06,green=.50,lie=.18,soft=.055,under=.55):
        """mown grass: shoots of two to four blades from one foot, dead and lying blades below"""
        g=s.g; k=max(n//3,1); foot=s.spots(k,rad,soft); own=g.normal(0,.10,k); j=g.integers(0,k,n); f=foot[j]+g.normal(0,.0035,(n,2)); hill=np.sin(foot[j,0]*21+own[0]*9)*np.cos(foot[j,1]*17+own[1]*9)
        L=tall*np.exp(g.normal(.10,.30,n))*(1+.16*hill); t0=np.abs(g.normal(.22,.24,n)); t1=np.abs(g.normal(.88,.48,n)); az=g.uniform(0,2*np.pi,n); cut=mow*(1+.10*hill)*g.uniform(.80,1.08,n); r=np.clip(g.normal(green,.13,n)+own[j],.04,.74); d=g.random(n)<dry; r[d]=g.uniform(.80,1.,d.sum())
        s.strips(f,g.uniform(-.010,.0,n),L,az,t0,t1,w*g.uniform(.62,1.32,n),r,cut,frayed=.13)
        m=int(n*under); f=s.spots(m,rad,soft); s.strips(f,g.uniform(-.004,.001,m),tall*g.uniform(.38,.80,m),g.uniform(0,2*np.pi,m),g.uniform(.15,.95,m),g.uniform(.2,.9,m),w*g.uniform(.75,1.45,m),np.clip(g.normal(green*.85,.13,m),.04,.74))                    # young ones below
        m=int(n*lie); f=s.spots(m,rad,soft); r=np.where(g.random(m)<.42,g.uniform(.80,.98,m),g.uniform(.05,.34,m)); s.strips(f,g.uniform(.001,.012,m),g.uniform(.022,.060,m),g.uniform(0,2*np.pi,m),g.uniform(1.25,1.55,m),g.uniform(-.05,.35,m),w*g.uniform(.7,1.4,m),r,None,twist=.25)
    # ---- herbs
    def leaf(s,at,az,tilt,L,W,rnd,mat=GREEN,rows=4,fold=.25,bend=.5,shape=lambda u:np.sin(np.pi*np.clip(u,0,1)**.8)**.8,mid=.0,wave=0.,h=.6):
        """one broad leaf: three points across (folded along its rib), rows along; tilt from flat upwards at the foot, sinking by bend"""
        g=s.g; u=np.linspace(0,1,rows+1); th=tilt-bend*u; d=L/rows; x=np.r_[0,np.cumsum(np.cos((th[1:]+th[:-1])/2)*d)]; z=np.r_[0,np.cumsum(np.sin((th[1:]+th[:-1])/2)*d)]; ww=W*.5*np.maximum(shape(u),.03); e=np.array([math.cos(az),math.sin(az)]); o=np.array([-e[1],e[0]]); v=[]
        for i in range(rows+1):
            for sg in(-1,0,1): p=np.array(at)[:2]+e*x[i]+o*(sg*ww[i]); v.append([p[0],p[1],at[2]+z[i]+abs(sg)*ww[i]*fold+(g.normal(0,wave) if i else 0)])
        f=[]
        for i in range(rows):
            a=3*i
            for c in(0,1): f+=[[a+c,a+c+1,a+c+4],[a+c,a+c+4,a+c+3]]
        r=np.tile([0,mid,0],rows+1)+rnd; s.put(v,f,h,np.clip(r,0,1),mat)
    def stem(s,p,q,w,rnd,mat=GREEN,n=2,sides=3,h0=.1,h1=.9,bow=None,w1=None):
        p,q=np.array(p,float),np.array(q,float); d=q-p; d/=np.linalg.norm(d)+1e-9; a=np.cross(d,[.31,.52,.79]); a/=np.linalg.norm(a); b=np.cross(d,a); an=np.arange(sides)*2*np.pi/sides; ring=np.cos(an)[:,None]*a+np.sin(an)[:,None]*b; v=[]; h=[]; w1=w if w1 is None else w1
        for i in range(n+1):
            u=i/n; c=p+(q-p)*u+(0 if bow is None else np.array(bow)*4*u*(1-u)); v.append(c+ring*(w+(w1-w)*u)*.5); h+=[h0+(h1-h0)*u]*sides
        f=[]
        for i in range(n):
            for k in range(sides): a_,b_=i*sides+k,i*sides+(k+1)%sides; f+=[[a_,b_,b_+sides],[a_,b_+sides,a_+sides]]
        s.put(np.concatenate(v),f,h,rnd,mat)
    def clover(s,n,rad,hi=(.018,.042),size=(.0065,.0105),rnd=(.18,.48),sorrel=False,spots=None):
        """three leaflets on a thin stalk; wood sorrel: hearts that hang a little"""
        g=s.g; P=s.spots(n,rad) if spots is None else spots
        for p in P:
            z=g.uniform(*hi); c=np.r_[p+g.normal(0,.010,2),z]; r=g.uniform(*rnd); s.stem([*p,-.008],c,.0009,r*.7,n=1); a0=g.uniform(0,6.28); L=g.uniform(*size); nod=g.normal(0,.22,2)
            for k in range(3):
                a=a0+k*2.094+g.normal(0,.08); e=np.array([math.cos(a),math.sin(a)]); o=np.array([-e[1],e[0]]); dr=(-.28 if sorrel else .10)+g.normal(0,.10); W=L*(.60 if sorrel else .46); V=[]
                for x,y in((.55,0),(.0,0),*(((.24,-.60),(.58,-.96),(.88,-.84),(1.,-.44),(.84,0),(1.,.44),(.88,.84),(.58,.96),(.24,.60)) if sorrel else ((.20,-.50),(.50,-.88),(.80,-.78),(.97,-.38),(.96,0),(.97,.38),(.80,.78),(.50,.88),(.20,.50)))): q=e*x*L+o*y*W; V.append([c[0]+q[0],c[1]+q[1],c[2]+dr*x*L+(abs(y)*(-.16 if sorrel else .10)-(.0 if x!=.55 else .02))*L+q@nod])
                s.put(V,[[0,m,m+1] for m in range(1,10)]+[[0,10,1]],.7,np.clip(r+(np.array([.03]+[0]*10) if sorrel else np.array([.13,.10]+[-.01]*9)),0,.5),GREEN)
    def daisy(s,p,flowers=2,tall=(.035,.075)):
        g=s.g; p=np.array(p)
        for k in range(int(g.integers(6,10))): a=g.uniform(0,6.28); s.leaf([*(p+g.normal(0,.004,2)),.002],a,g.uniform(.15,.7),g.uniform(.018,.032),g.uniform(.007,.011),g.uniform(.08,.38),rows=3,shape=lambda u:.22+.78*np.clip((u-.25)/.45,0,1)*np.clip((1.05-u)/.25,0,1)**.5,bend=.7)
        for k in range(flowers):
            z=g.uniform(*tall); c=np.r_[p+g.normal(0,.016,2),z]; s.stem([*p,0],c,.0013,.35,n=3,sides=4,bow=np.r_[g.normal(0,.004,2),0]); t=g.normal(0,.22,2); n=int(g.integers(26,36)); Rr=g.uniform(.0095,.0125); cup=g.uniform(-.05,.45); V=[];F=[];R=[]
            up=np.array([t[0],t[1],1.]); up/=np.linalg.norm(up); ex=np.cross([0,1,0],up); ex/=np.linalg.norm(ex); ey=np.cross(up,ex)
            for i in range(n):
                a=6.283*i/n+g.normal(0,.05); e=ex*math.cos(a)+ey*math.sin(a); o=ey*math.cos(a)-ex*math.sin(a); L=Rr*g.uniform(.86,1.06); w=.00095*Rr/.011; cu=cup+g.normal(0,.08); lay=.0004*(i%2); b=len(V); V+=[c+e*.0022+up*lay-o*w*.6,c+e*.0022+up*lay+o*w*.6,c+e*L*.72+up*(lay+L*.72*cu*.45)-o*w*1.25,c+e*L*.72+up*(lay+L*.72*cu*.45)+o*w*1.25,c+e*L+up*(lay+L*cu*.62)-o*w*.6,c+e*L+up*(lay+L*cu*.62)+o*w*.6]; F+=[[b,b+1,b+3],[b,b+3,b+2],[b+2,b+3,b+5],[b+2,b+5,b+4]]; R+=[.985]*4+[.97]*2
            b=len(V)
            for j,(rr,zz) in enumerate(((.0036,.0004),(.0031,.0018),(.0017,.0026))):
                for i in range(9): a=6.283*(i+.5*j)/9; V.append(c+(ex*math.cos(a)+ey*math.sin(a))*rr+up*zz)
            V.append(c+up*.0029); T=b+27
            for j in range(2):
                for i in range(9): q0,q1=b+9*j+i,b+9*j+(i+1)%9; F+=[[q0,q1,q1+9],[q0,q1+9,q0+9]]
            for i in range(9): F.append([b+18+i,b+18+(i+1)%9,T])
            s.put(V,F,.9,R+[.70]*28,GREEN)
    def clover_head(s,p,z):
        """white clover: a ball of narrow little flowers, the lower ones already brown"""
        g=s.g; c=np.r_[np.array(p)+g.normal(0,.008,2),z]; s.stem([*p,0],c,.0013,.3,n=2,sides=3); V=[];F=[];R=[]
        for i in range(46):
            u=(i+.5)/46; el=1.45-u*2.35; a=i*2.39996; e=np.array([math.cos(a)*math.cos(el),math.sin(a)*math.cos(el),math.sin(el)]); o=np.cross(e,[0,0,1.]); o/=np.linalg.norm(o)+1e-9; L=.0066*g.uniform(.8,1.1); b=len(V); V+=[c+e*.0012,c+e*L*.7-o*.0011,c+e*L*.7+o*.0011,c+e*L+np.array([0,0,.0012])]; F+=[[b,b+1,b+2],[b+1,b+3,b+2]]; R+=[.55,.96,.96,.99] if u<.80 else [.5,.80,.80,.84]
        s.put(V,F,.9,R,GREEN)
    def plantain(s,p,size=1.,n=6,broad=True):
        g=s.g; a0=g.uniform(0,6.28)
        for k in range(n): L=g.uniform(.030,.056)*size; s.leaf([*(np.array(p)+g.normal(0,.003,2)),.001],a0+k*2.4+g.normal(0,.2),g.uniform(.12,.55),L,L*(g.uniform(.46,.60) if broad else .2),g.uniform(.10,.42),rows=5,fold=.22,bend=g.uniform(.4,.8),shape=lambda u:np.where(u<.24,.16,np.sin(np.pi*np.clip((u-.20)/.80,0,1)**.75)**.75),mid=.10,wave=.0006)
    # ---- the floor of the forest
    def needles(s,n,rad,fresh=.03):
        """fallen needles of the spruce, criss cross, some on edge"""
        g=s.g; f=s.spots(n,rad,min(.07,rad*.28)); r=np.where(g.random(n)<fresh,g.uniform(.0,.1,n),g.uniform(.22,.72,n)); a=g.uniform(0,2*np.pi,n); L=g.uniform(.011,.021,n); up=g.normal(0,.16,n); z=np.abs(g.normal(0,.0050,n))+.0015; w=g.uniform(.0009,.0014,n); e=np.stack([np.cos(a),np.sin(a),up],1); o=np.stack([-np.sin(a),np.cos(a),g.normal(0,.5,n)],1); o/=np.linalg.norm(o,axis=1,keepdims=True); c=np.c_[f,z]; bow=np.c_[-np.sin(a),np.cos(a)]*(g.normal(0,.0012,n))[:,None]; m=c.copy(); m[:,:2]+=bow
        P=np.stack([c-e*(L/2)[:,None]-o*(w*.3)[:,None],m-o*(w/2)[:,None],m+o*(w/2)[:,None],c+e*(L/2)[:,None]],1); b=(np.arange(n)*4)[:,None]; s.put(P.reshape(-1,3),np.concatenate([b+np.array([[0,1,2]]),b+np.array([[1,3,2]])]),.0,np.repeat(r,4),LITTER)
    def twig(s,p,L,w,az=None,sub=2,lift=.006):
        """a dead twig: some bends, broken side twigs, it lies on the others"""
        g=s.g; az=g.uniform(0,6.28) if az is None else az; k=max(int(L/.028),2); q=np.r_[p,w*.4+g.uniform(0,lift)]; v=[q]; a=az
        for i in range(k): a+=g.normal(0,.16); q=q+np.r_[math.cos(a),math.sin(a),0]*L/k; q[2]=max(w*.35,v[-1][2]+g.normal(0,.0035)); v.append(q)
        rn=g.uniform(0,1)
        for i in range(k): s.stem(v[i],v[i+1],w*(1-.62*i/k),rn,WOOD,n=1,sides=5 if w>.0025 else 4,h0=0,h1=0,w1=w*(1-.62*(i+1)/k))
        for j in range(sub):
            i=int(g.integers(1,k)) if k>1 else 1; b=a+g.choice([-1,1])*g.uniform(.5,1.1); l=L*g.uniform(.12,.40); s.stem(v[i],v[i]+np.r_[math.cos(b)*l,math.sin(b)*l,g.uniform(-.002,.012)],w*.55,rn,WOOD,n=2,sides=3,h0=0,h1=0,w1=w*.22,bow=np.r_[g.normal(0,.003,2),0])
    def cone(s,p,L=.095,D=.030,az=None,open_=.5):
        """cone of a spruce, lying: scales in spirals, each a small bent tongue"""
        g=s.g; az=g.uniform(0,6.28) if az is None else az; e=np.array([math.cos(az),math.sin(az),g.normal(0,.05)]); e/=np.linalg.norm(e); o=np.array([-e[1],e[0],0]); o/=np.linalg.norm(o); up=np.cross(e,o); c=np.r_[p,D*.42]; n=int(150*L/.095); prof=lambda u:np.sin(np.pi*(.10+.86*u)**.80)**.62; V=[];F=[];H_=[]
        s.stem(c-e*L*.47,c+e*L*.46,D*.52,.2,WOOD,n=4,sides=7,h0=0,h1=0,w1=D*.28)
        for i in range(n):
            u=(i+.3)/n; a=i*2.39996+g.normal(0,.05); r=D*.5*prof(u); d=o*math.cos(a)+up*math.sin(a); t=np.cross(e,d); x=c+e*(u-.5)*L; w=.0072*(D/.03)*(.55+.45*prof(u)); l=.0135*(L/.095)*(.7+.3*prof(u)); out=.16+.34*open_*prof(u)*g.uniform(.6,1.2); b=len(V)
            for a1,w1,h1 in((-.25,.34,.52),(.40,.92,.86),(.78,.80,1.03),(1.,.22,1.0+out*.35)): y=x+e*a1*l+d*r*(h1+out*max(a1,0)); V+=[y-t*w1*w*.5-d*.0008*(w1>.5),y+d*.0008,y+t*w1*w*.5-d*.0008*(w1>.5)]
            for k in range(3):
                for q in(0,1): j=b+3*k+q; F+=[[j,j+1,j+4],[j,j+4,j+3]]
        s.put(V,F,0,.5,WOOD)
    def dry_leaf(s,p,L=.055,rnd=None):
        """a brown leaf of a beech from last autumn: curled, its rim uneven"""
        g=s.g; a=g.uniform(0,6.28); W=L*g.uniform(.52,.66); rows=6; r=g.uniform(.45,1.) if rnd is None else rnd; roll=g.uniform(-22,30); arch=g.uniform(-7,12); t=g.normal(0,.16,2); e=np.array([math.cos(a),math.sin(a)]); o=np.array([-e[1],e[0]]); V=[]; R=[]
        for i in range(rows+1):
            u=i/rows; w=W*.5*max(math.sin(math.pi*u**.85)**.75,.04)
            for q in(-1,-.5,0,.5,1): x=(u-.5)*L; y=q*w*(1+g.normal(0,.05)); z=.004+roll*y*y+arch*x*x+x*t[0]+y*t[1]+g.normal(0,.0008)+(.0012 if q==0 else 0); f=np.array(p)+e*x+o*y; V.append([f[0],f[1],z]); R.append(np.clip(r-(.16 if q==0 else 0)+g.normal(0,.04),.0,1))
        V=np.array(V); V[:,2]+=.0015-min(V[:,2].min(),0)*.8; F=[]
        for i in range(rows):
            for q in range(4): j=5*i+q; F+=[[j,j+1,j+6],[j,j+6,j+5]]
        s.put(V,F,0,R,LITTER)
    def moss(s,p,rad,n,tall=.0085,green=.27):
        """a cushion: short dense shoots on a low hill, they stand away from its middle"""
        g=s.g; r=np.sqrt(g.random(n)); a=g.uniform(0,2*np.pi,n); f=np.stack([r*np.cos(a)*rad,r*np.sin(a)*rad*.8],1)+g.normal(0,rad*.10,(n,2)); hill=np.maximum(1-(np.hypot(f[:,0],f[:,1])/rad)**2,-.2)+.12*np.sin(f[:,0]*160)*np.cos(f[:,1]*140); s.strips(np.array(p)+f,.016*rad/.08*hill-.004,tall*g.uniform(.6,1.25,n),a+g.normal(0,.7,n),np.clip(r*.7+g.normal(0,.25,n),0,1.2),g.normal(.35,.3,n),g.uniform(.0010,.0018,n),np.clip(g.normal(green,.10,n),.02,.66),None,twist=.9)
def patches():
    """name -> patch"""
    P={}
    def new(n,seed): P[n]=Patch(seed); return P[n]
    # the lawn near the eye, 65 cm wide with a thin edge: long, short, with plantain, with some clover, one with much dry grass
    for i,(n,tall,mow,dry,green) in enumerate(((1000,.050,.056,.07,.52),(1000,.056,.064,.05,.55),(960,.044,.050,.08,.48),(960,.050,.056,.07,.51),(980,.047,.054,.15,.55))):
        q=new('lawn_%d'%i,700+i); q.turf(n,.27,tall,mow,dry=dry,green=green)
        if i==2: [q.plantain(p,g_) for p,g_ in zip(q.spots(2,.17),(1.,.8))]; q.clover(8,.2)
        if i==3: q.clover(34,.24)
    # what grows in some places of it
    q=new('lawn_clover_0',711); q.clover(140,.24); q.turf(170,.27); q=new('lawn_clover_1',712); q.clover(110,.22,hi=(.022,.050)); q.turf(200,.27); [q.clover_head(p,q.g.uniform(.05,.075)) for p in q.spots(4,.18)]
    for i in(0,1):
        q=new('lawn_daisy_%d'%i,721+i)
        for p,k in zip(q.spots(6+2*i,.20),(3,2,1,4,0,2,3,1)): q.daisy(p,k)
        q.turf(140,.25)
    # where people walk: short, thin, flat plants
    for i in(0,1):
        q=new('lawn_worn_%d'%i,731+i); q.turf(430,.23,.026,.030,w=.0021,dry=.18,green=.50,lie=.45,soft=.075); [q.plantain(p,q.g.uniform(.55,.9),n=7) for p in q.spots(3+i,.19)]; q.clover(10,.22,hi=(.006,.016),size=(.005,.008))
    # the lawn farther away: 1.5 m wide, broader blades in small bunches
    for i in(0,1,2):
        q=new('lawn_far_%d'%i,741+i); q.turf(1150,.68,(.050,.056,.047)[i],(.056,.064,.052)[i],w=.0062,dry=(.07,.07,.13)[i],green=(.53,.56,.54)[i],lie=.06,soft=.13,under=0.)
    # below the tall grass of the meadow: young shoots, leaves that lie, clover
    for i in(0,1,2):
        q=new('sward_%d'%i,751+i); g=q.g; n=620; f=q.spots(n,.30,.07); d=g.random(n)<(.10,.16,.12)[i]; r=np.clip(g.normal(.36,.15,n),.04,.74); r[d]=g.uniform(.8,1.,d.sum()); q.strips(f,g.uniform(-.01,0,n),g.uniform(.06,.17,n),g.uniform(0,2*np.pi,n),np.abs(g.normal(.35,.28,n)),np.abs(g.normal(.95,.45,n)),g.uniform(.0024,.0048,n),r); m=170; q.strips(q.spots(m,.30,.07),g.uniform(.002,.02,m),g.uniform(.05,.13,m),g.uniform(0,2*np.pi,m),g.uniform(1.25,1.6,m),g.uniform(-.05,.3,m),g.uniform(.0024,.005,m),np.where(g.random(m)<.5,g.uniform(.80,1.,m),g.uniform(.04,.3,m)),None,twist=.25)
        if i==1: q.clover(46,.27,hi=(.03,.08),size=(.008,.014))
        if i==2: [q.plantain(p,2.1,n=6,broad=False) for p in q.spots(2,.2)]
    # the floor of the forest
    q=new('litter_0',761); q.needles(900,.27); [q.twig(p,q.g.uniform(.05,.19),q.g.uniform(.0016,.0036)) for p in q.spots(8,.22)]
    q=new('litter_1',762); q.needles(800,.27); q.cone([.05,-.04],.098,.030,open_=.7); q.cone([-.13,.10],.062,.026,open_=.3); [q.twig(p,q.g.uniform(.05,.24),q.g.uniform(.0016,.0046)) for p in q.spots(5,.22)]
    q=new('litter_2',763); q.needles(400,.28); [q.moss(p,r,int(1350*r*r/.01)) for p,r in(((.02,.03),.115),((-.15,-.08),.075),((.13,-.13),.06))]; [q.twig(p,q.g.uniform(.06,.16),.002) for p in q.spots(4,.24)]
    q=new('litter_3',764); q.needles(600,.27); [q.dry_leaf(p,q.g.uniform(.038,.068)) for p in q.spots(15,.21)]; [q.twig(p,q.g.uniform(.06,.22),q.g.uniform(.002,.004)) for p in q.spots(4,.2)]
    q=new('litter_4',765); q.needles(400,.28); q.clover(62,.20,hi=(.030,.060),size=(.012,.019),rnd=(.26,.49),sorrel=True); q.moss((.06,.02),.09,1050); [q.twig(p,.1,.002) for p in q.spots(2,.2)]
    q=new('litter_5',766); q.needles(700,.27); q.moss((-.08,.05),.07,650,tall=.011,green=.40); q.twig([-.10,-.10],.34,.0075,az=.5,sub=4,lift=.002); [q.twig(p,q.g.uniform(.05,.14),.0018) for p in q.spots(5,.22)]; [q.dry_leaf(p,.045) for p in q.spots(4,.2)]
    for i in(0,1): q=new('litter_needles_%d'%i,771+i); q.needles(760,.115)                                    # small, because the floor of the forest is uneven: a wide flat patch would lie half in the earth
    return P
# ------------------------------------------------------------ in Blender
def flat(name,cols,own,back,through,share,rough):
    """a leaf that lets light through, the same graph as leaf_mat in mk_plants.py with other numbers"""
    from lib import material
    m,t=material(name); r=t('Attribute',attribute_name='rnd').outputs['Fac']; oi=t('ObjectInfo').outputs['Random']; a=t.ramp(r,cols); a=t.mix(1,a,t.ramp(oi,own),'MULTIPLY'); bf=t('NewGeometry').outputs['Backfacing']; a2=t.mix(bf,a,t.mix(.35,a,back)); b=t('BsdfPrincipled',{'Base Color':a2,'Roughness':rough,'Specular IOR Level':.30}); tr=t('BsdfTranslucent',{'Color':t.mix(1,a,through,'MULTIPLY')}); t.surf(t('MixShader',{0:share,1:b,2:tr})); return m
def blade(name,cols,through):
    """grass, the same graph as blade_mat in mk_plants.py with other numbers"""
    from lib import material
    m,t=material(name); h=t('Attribute',attribute_name='h').outputs['Fac']; r=t('Attribute',attribute_name='rnd').outputs['Fac']; oi=t('ObjectInfo').outputs['Random']; P=t('NewGeometry').outputs['Position']; a=t.ramp(r,cols); a=t.mix(t.math('POWER',h,1.3),t.mix(1,a,(.55,.62,.62),'MULTIPLY'),t.mix(1,a,(1.36,1.28,1.10),'MULTIPLY'))
    big=t('TexNoise',{'Vector':P,'Scale':.11,'Detail':4.}).outputs[0]; a=t.mix(1,a,t.ramp(big,[(.32,(.84,.94,.82)),(.5,(1,1,1)),(.68,(1.20,1.09,.92))]),'MULTIPLY'); a=t.mix(1,a,t.mix(oi,(.88,.92,.88),(1.12,1.07,1.02)),'MULTIPLY')
    b=t('BsdfPrincipled',{'Base Color':a,'Roughness':.50,'Specular IOR Level':.35}); tr=t('BsdfTranslucent',{'Color':t.mix(1,a,through,'MULTIPLY')}); t.surf(t('MixShader',{0:.38,1:b,2:tr})); return m
def surfaces():
    """the four materials of this script"""
    from lib import material; from mats import noise; one=[(0,(.90,.96,.92)),(.4,(1,1,1)),(.75,(1.10,1.05,.94)),(1,(.97,.96,.90))]
    blade('lawn_blade',[(0,(.086,.160,.046)),(.35,(.133,.226,.068)),(.62,(.200,.272,.088)),(.80,(.300,.315,.122)),(.90,(.44,.385,.200)),(1,(.56,.47,.28))],(1.25,1.25,.85))
    flat('lawn_green',[(0,(.040,.090,.018)),(.5,(.115,.200,.040)),(.72,(.70,.43,.02)),(1,(.80,.79,.76))],one,(.36,.42,.28),(1.20,1.24,.70),.30,.50)
    flat('lawn_litter',[(0,(.060,.080,.020)),(.22,(.075,.038,.015)),(.62,(.150,.076,.027)),(1,(.225,.128,.050))],[(0,(.80,.80,.82)),(.4,(1,1,1)),(.75,(1.18,1.08,.96)),(1,(.92,.88,.84))],(.22,.17,.12),(1.10,.90,.60),.16,.85)
    m,t=material('lawn_wood'); p=t('TexCoord').outputs['Object']; n=noise(t,t('Mapping',{0:p,3:(40,40,22.)}),1.,6.,.6); t.surf(t('BsdfPrincipled',{'Base Color':t.mix(n,(.055,.041,.029),(.175,.135,.095)),'Roughness':.9,'Normal':t('Bump',{'Height':n,'Strength':.6,'Distance':.002})}))
def add():
    """the patches and their materials into the open file (called at the end of mk_plants.py too)"""
    import bpy; from lib import mesh
    for o in [o for o in bpy.data.objects if o.name.startswith(('lawn_','sward_','litter_'))]: me=o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    for n in NAMES[1:]:
        if n in bpy.data.materials: bpy.data.materials.remove(bpy.data.materials[n])
    c=bpy.data.collections.get('green') or bpy.data.collections.new('green'); c.name in bpy.context.scene.collection.children or bpy.context.scene.collection.children.link(c)
    surfaces()
    M=[bpy.data.materials[n] for n in NAMES]; tot=0
    for n,q in patches().items():
        v,f,h,r,mi=q.out(); u=np.unique(mi); mesh(n,v,f,mats=[M[k] for k in u],mi=np.searchsorted(u,mi),attrs={'h':h,'rnd':r},coll=c); tot+=len(f); print('  %-16s %6d triangles, %4.0f cm wide, %4.1f cm high'%(n,len(f),np.ptp(v[:,0])*100,v[:,2].max()*100))
    print('LAWN',tot,'triangles')
def make():
    import bpy; sys.path.insert(0,B+'py'); bpy.ops.wm.open_mainfile(filepath=B+'lib/plants.blend'); add(); f=B+'lib/plants.new.blend'; bpy.ops.wm.save_as_mainfile(filepath=f,copy=True,compress=False); os.replace(f,B+'lib/plants.blend')
def write():
    """the patches as models of the game, with the same steps as pack.py, but straight from the numbers: the other models of the library are not touched"""
    import pack,glm; tot=[0,0]
    for n,q in patches().items():
        v,f,h,r,mi=q.out(); a=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); N=np.zeros_like(v); [np.add.at(N,f[:,k],a) for k in range(3)]; ln=np.linalg.norm(N,axis=1); N[ln<1e-14]=(0,0,1.); N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-14)
        c=np.zeros((f.size,8),np.float32); c[:,2]=h[f.reshape(-1)]; c[:,3]=r[f.reshape(-1)]; (e,)=pack.weld(v[f].reshape(-1,3),N[f].reshape(-1,3),c,np.array(NAMES)[mi],'plants_'+n,'plants',{2,3},{'h','rnd'},0.,.0002)
        b=glm.write(B+'game/pkg/'+e[0]+'.glm',*e[1:6],step=e[6],nbit=e[7],cstep=e[8],name=e[0],lib='plants',kind='solid',at=[0.,0.,0.]); tot[0]+=len(e[4]); tot[1]+=b; print('  %-24s %6d triangles %4d kB'%(e[0],len(e[4]),b//1000))
    print('models',len(patches()),'triangles',tot[0],'kB',tot[1]//1000)
def inv():
    """the list of all materials again, after "make" """
    import subprocess,json; f=B+'game/inv/plants.json'; subprocess.run([H+'bl.sh','-P',B+'py/q_inv.py','--','lib/plants.blend','game/inv/plants.new.json'],check=True,stdout=subprocess.DEVNULL); a,b=(json.load(open(x))['materials'] for x in(f,B+'game/inv/plants.new.json')); ch=[k for k in a if b.get(k,{}).get('nodes')!=a[k]['nodes'] and k not in NAMES[1:]]; print('materials',len(a),'->',len(b),'new',sorted(set(b)-set(a)),'old ones that changed',ch); ch and sys.exit('something else in plants.blend is not what it was'); os.replace(B+'game/inv/plants.new.json',f)
def count(a):
    import cover as C,glm,io,contextlib; T=C.Tiles(); nt={}
    for x,y in zip(a[::2],a[1::2]):
        sh=C.Shade((x-200,y-200,x+200,y+200)); D={}
        def look(p,q): z,gx,gy,M=T(p,q); return z,gx,gy,C.layers_of(M,p,q,sh)
        z=look(np.array([x]),np.array([y]))[0][0]+1.66
        with contextlib.redirect_stdout(io.StringIO()) as s: O=C.grow(x,y,look,170.)
        for k,Q in O.items():
            if k not in nt: nt[k]=glm.read(C.PK+k+'.glm')[0]['nt']
            d=np.linalg.norm(Q.reshape(-1,3,4)[:,:,3]-[x,y,z],axis=1); 
            for r in(14,45,170): D[r]=D.get(r,0)+int((d<r).sum())*nt[k]
        print('%.0f %.0f: million triangles'%(x,y),' '.join('within %d m %.1f'%(r,v/1e6) for r,v in D.items()),'| pieces',' '.join(s.getvalue().split()),flush=True)
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]; sys.path.insert(0,H)
    if a[:1]==['make']: make()
    elif a[:1]==['write']: write()
    elif a[:1]==['inv']: inv()
    elif a[:1]==['count']: count([float(q) for q in a[1:]])
    else: print(__doc__)
