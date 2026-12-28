"""where everything of the quay stands. Runs outside of Blender"""
from st_quay_base import *
BL=(1.0,1.12,1.22,1.34,1.42,1.50,1.58,1.66,1.76,1.86,1.98,2.18,1.46,1.62); WL=(.52,.66,.78,.92,1.08,.60); SL=(1.02,.86,1.18,.70,.95,1.10); TOP,OLD=1.325,1.297; NRUN=-3.42      # lengths of the stones as in st_quay_stone.py; top of the edge, top of the old coping, place of the runnel
class Plan:
    def __init__(s): s.P={}; s.g=np.random.default_rng(7)
    def put(s,n,M): s.P.setdefault(n,[]).append(M)
    def row(s,T,a,b,L,gap,fn,names):
        """stones of different lengths one after the other from metre a to metre b; fn(name, middle, place, direction, side, length)"""
        x=a; last=-1
        while b-x>min(L)*.5:
            left=b-x; k=[i for i in range(len(L)) if L[i]+gap[1]<=left+.12 and i!=last] or [int(np.argmin(L))]; fit=[i for i in k if abs(left-L[i])<.10 or left-L[i]>min(L)+.02] or k; i=int(s.g.choice(fit)); e=s.g.uniform(*gap); m=x+L[i]/2+e; p,t,n=T.at(m); fn(names%i,m,p,t,n,L[i]); x+=L[i]+e; last=i
def edge(q):
    a,i0,i1=shore(); S=Track(a); s0,s1=S.L[i0]-.4,S.L[i1]+.6; g=q.g; S.s0,S.s1=s0,s1
    def blk(n,m,p,t,nn,L): sink=(g.random()<.10)*g.uniform(.006,.020); q.put(n,flat(p+nn*g.normal(0,.006),t,TOP+g.normal(0,.0025)-sink,g.normal(0,.0035),g.normal(0,.006)))
    q.row(S,s0,s1,BL,(.005,.012),blk,'block_%02d')
    for c in range(6): q.row(S,s0-g.uniform(0,.3),s1,WL,(.0,.006),lambda n,m,p,t,nn,L:q.put(n,flat(p,t,0.)),'wall_%d%%d'%c)
    for u in np.arange(s0+1.,s1,2.): p,t,n=S.at(u); q.put('back',flat(p,t,0.))
    for k,u in enumerate(np.arange(s0+.5,s1,1.)):
        p,t,n=S.at(u,-.505); z=float(gz(*(p-n*.26))); r=(OLD-min(max(z,OLD-.06),OLD+.01))/.50; q.put('rim_%d'%g.integers(5),flat(p,t,OLD-r*.25+.001,0,r))
    for e,sg in((s0,-1),(s1,1)):                                                     # both ends: two blocks back to the land, a few big stones on the beach
        p,t,n=S.at(e); y=-.27
        for i in(7,3): L=BL[i]; c=p+t*sg*.262+n*(y-L/2+.52); q.put('block_%02d'%i,flat(c,n,TOP-.004-.02*(y<-1),0,0)); y-=L+.008
        for j,(c,w) in enumerate(((.62,1.08),(1.70,.92),(2.6,.78))):
            for k in range(3): q.put('wall_%d%d'%(k,WL.index(w)),flat(p+t*sg*(.05+k*.0)+n*(.52-c),-n*sg,0.) if sg<0 else flat(p+t*sg*.05+n*(.52-c),n*-1,0.))
    return S
def ground(q,S,A,trees,skip):
    """bands of slabs, the runnel and the border of the quay"""
    g=q.g; s0,s1=S.s0,S.s1; inner=lambda u:next((o for o in np.arange(2.,9.,.1) if pick(A['quay'],*S.at(u,-o)[0])<.5),None); free=lambda p,r:all(np.hypot(p[0]-x,p[1]-y)>r+k for x,y,k in skip)
    B_=[T for T in borders(A['quay'],.35,20.)]; keep=lambda p:S.near(*p)[1]>1.1
    for T in B_:
        def stone(n,m,p,t,nn,L):
            if keep(p) and free(p,.2): q.put(n,lay(p-nn*.12,t,L/2,.2,.011,.03))
        q.row(T,.2,T.end-.1,SL,(.006,.014),stone,'slab_%d')
    for u in np.arange(s0+3.2,s1-1.5,8.5):
        w=inner(u)
        if w is None: continue
        for j in(-.207,.207):
            for a,b in((-w+.12,NRUN-.20),(NRUN+.20,-.76)):
                L_=Track([S.at(u+j,v)[0] for v in np.linspace(a,b,9)]); q.row(L_,g.uniform(0,.02),L_.end,SL,(.006,.012),lambda n,m,p,t,nn,L:free(p,.45) and q.put(n,lay(p,t,L/2,.2,.011,.03)),'slab_%d')
    for u in np.arange(s0+1.2,s1-1.2,1.):
        p,t,n=S.at(u,NRUN)
        if free(p,.1) and pick(A['quay'],*p)>.4: q.put('runnel_%d'%g.integers(5),lay(p,t,.5,.18,.002))
def streets(q,A,HS,walk):
    """kerbs, gutters and the pavement up to the houses"""
    g=q.g; KN=len(borders(A['lane'])); done=[]; soft=lambda x,w:gaussian_filter1d(np.asarray(x,float),w,mode='nearest')
    for T in borders(A['lane'],.5,12.):
        u=np.arange(.5,T.end-.4,1.); p,t,n=T.at(u,.05); z=soft(gz(p[:,0],p[:,1]),1.2); out=T.at(u,.9)[0]; low=(segs(p[:,0],p[:,1],CARS)<1.7)|(pick(A['path'],out[:,0],out[:,1])>.35)|(np.hypot(p[:,0]+168.5,p[:,1]-2741.5)<4.5)
        for x,y,r in walk: low|=np.hypot(p[:,0]-x,p[:,1]-y)<r
        lw=soft(low,.8); age=nz_(p*[.09,.09]); top=z+.075*(1-lw)+.018*lw; quay=pick(A['quay'],*T.at(u,.5)[0].T)>.5
        for i in range(len(u)):
            if inhouse(p[i,0],p[i,1],HS,.05): continue
            k=int(g.choice([0,1,2,3,4,5],p=[.34,.20,.14,.05,.13,.14] if age[i]>0 else [.10,.24,.20,.13,.28,.05])); a,b=max(i-1,0),min(i+1,len(u)-1); pi=(top[b]-top[a])/max(u[b]-u[a],.5)+g.normal(0,.006); sink=(g.random()<.09)*g.uniform(.008,.028)*(1-lw[i]); M=flat(p[i]+n[i]*g.normal(0,.006),t[i]+n[i]*g.normal(0,.010),top[i]+g.normal(0,.003)-sink,pi,g.normal(0,.03 if sink else .012)); q.put('kerb_%d'%k,M)
            c,_,_=T.at(u[i],-.148); q.put('gutter_%d'%g.integers(5),lay(c,t[i],.5,.115,.0)); done.append((*p[i],*t[i]))
            if g.random()<.16 and lw[i]<.3: c=T.at(u[i]+.5,.05+g.uniform(-.05,.09))[0]; q.put('tuft_%d'%g.integers(3),at(c[0],c[1],float(gz(*c))-.004,math.degrees(math.atan2(-t[i,1],t[i,0]))+g.choice([0,180])+g.normal(0,4),size=g.uniform(.7,1.25)))
            r=np.arange(.2,3.7,.1); rr=T.at(np.full(len(r),u[i]),.05+r)[0]; hit=inhouse(rr[:,0],rr[:,1],HS)
            if hit.any():
                d=r[np.argmax(hit)]; o=.065+.25
                while o-.25<d-.03: c=T.at(u[i],.05+o)[0]; q.put('sett_%d'%g.integers(4),lay(c,t[i],.5,.25,.004)); done.append((*c,0,0)); o+=.5
    return np.array(done)
def roadkerbs(q):
    """kerbs along the first 60 m of the two roads that leave the village: they are models that lie 5 cm above the ground"""
    import glm; g=q.g
    for n in('road_station','road_hill'):
        V=[]
        for f in sorted(f for f in os.listdir(PK+'road') if f.startswith(n))[:2]: Q,v,nn,c,_=glm.read(PK+'road/'+f); V.append(v+np.array(Q.get('at',[0,0,0])))
        V=np.concatenate(V).astype(float); V=V[V[:,2]>gz(V[:,0],V[:,1])-.02]; x,P=line(n); P=np.asarray(P,float); T=Track(P); E={1:[],-1:[]}; U=np.arange(6.5,60,1.)
        for u in U:
            p,t,nn=T.at(u); w=V[:,:2]-p; k=np.abs(w@t)<.4; o=w[k]@nn
            for s in(1,-1): r=(o*s)[(o*s>1.5)&(o*s<4.2)]; E[s].append(r.max() if len(r) and r.max()<3.3 else np.nan)
        for s in(1,-1):
            e=np.array(E[s]); med=np.nanmedian(e); ok=np.isfinite(e)&(np.abs(e-med)<.75); e=gaussian_filter1d(np.where(ok,e,med),1.5)
            for u,w,o in zip(U,e,ok):
                if not o: continue
                p,t,nn=T.at(u,s*(w+.055)); r=T.at(u,s*(w-.12))[0]; low=u<9 or 27<u<32; z=float(gz(*r))+.05+(.018 if low else .072); a,b=(float(gz(*(r+t*d))) for d in(-.5,.5)); q.put('kerb_%d'%g.choice([0,1,2,3,4,5],p=[.2,.24,.18,.1,.2,.08]),flat(p,t*-s,z+g.normal(0,.003)-(g.random()<.1)*g.uniform(.01,.03),-s*(b-a)+g.normal(0,.006),g.normal(0,.014)))
                if g.random()<.2 and not low: c=T.at(u+.5,s*(w+.16))[0]; q.put('tuft_%d'%g.integers(3),at(c[0],c[1],float(gz(*c))-.004,g.uniform(0,360),size=g.uniform(.6,1.1)))
def nz_(p,sd=5): from noise import fbm; return fbm(p[:,0],p[:,1],0*p[:,0]+sd,scale=1.,oct=2,seed=sd)
def drip(q,HS,A,done,skip):
    """the strip of round stones along the walls"""
    g=q.g; from scipy.spatial import cKDTree; K=cKDTree(done[:,:2])
    for n,M,(a,b,c,d,_) in HS:
        for (u0,v0),(u1,v1) in(((a,c),(b,c)),((b,c),(b,d)),((b,d),(a,d)),((a,d),(a,c))):
            L=math.hypot(u1-u0,v1-v0); e=np.array([u1-u0,v1-v0])/L; o=np.array([e[1],-e[0]])
            for s in np.linspace(.25,L-.25,math.ceil(L)): w=np.array([u0,v0])+e*s+o*.27; p=M[:2,:2]@w+M[:2,3]; dr=M[:2,:2]@e; (K.query(p)[0]>.42 and pick(A['lane'],*p)<.3 and not inhouse(p[0],p[1],HS) and all(math.hypot(p[0]-x,p[1]-y)>r+.4 for x,y,r in skip) and not any(m==n and False for m in())) and q.put('pebble_%d'%g.integers(4),lay(p,dr,.5,.25,.006))
def trees():
    z=np.load(PL+'forest.npz'); N=[str(n) for n in z['names']]; k=np.array([n.startswith('broad') for n in N])[z['kind']]&(z['x']>X0)&(z['x']<X1)&(z['y']>Y0)&(z['y']<Y1); return np.c_[z['x'],z['y'],z['s']][k].astype(float)
def place(b):
    A=maps(); HS=houses(); q=Plan(); S=edge(q); tr=[(x,y,.85) for x,y,s in trees() if pick(A['quay'],x,y)>.5]; ground(q,S,A,tr,tr); done=streets(q,A,HS,[]); roadkerbs(q); drip(q,HS,A,done,[(-174.,2674.6,4.5)])
    import st_quay_yard as Y; Y.place(b,q,S,A,HS,tr,done)
    have={f[5:-4] for f in os.listdir(PK+'story') if f.startswith('quay_')} if os.environ.get('HAVE') else None
    for n,M in sorted(q.P.items()):
        if have is None or n in have: b.model('quay_'+n,Y.WHAT.get(n,'wall' if n.startswith(('wall','block','stairs','back')) else 'road' if n.startswith(('rim','gutter','sett','pebble','kerb','slab','runnel')) else 'thing'),M,**Y.HARD.get(n,{}))
