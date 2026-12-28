"""all stones of the houses, one by one: feet of the walls, steps, garden walls, the edging of the graves and the low wall around them. The way of laying stones is that of the valley (stone.py)
Runs outside of Blender:   venv/bin/python st_houses_stone.py [names]   -> geo/st_houses_stone_<name>.npz"""
import sys,os; sys.dont_write_bytecode=True; H=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path.insert(0,H); from stone import *; from st_houses_base import *
GEO=B_+'geo/st_houses_stone_'
class St(Stones):
    def __init__(s,seed,cell=.05): super().__init__(seed,cell); s.k0=0; s.c0=0; s.f0=0
    def mark(s): s.k0,s.c0,s.f0=len(s.V),len(s.CV),len(s.F); return s
    def move(s,fun): s.V[s.k0:]=[fun(v) for v in s.V[s.k0:]]; s.CV[s.c0:]=[fun(v) for v in s.CV[s.c0:]]; return s
    def arrays(s,err=.0018):
        v=np.concatenate(s.V).astype(np.float64); f=np.concatenate(s.F).astype(np.int64); k=np.concatenate(s.K); sid=np.concatenate(s.S).astype(np.float32); tn=np.concatenate(s.T).astype(np.float32); A,B_,C=(v[f[:,i]] for i in(0,1,2)); fn=np.cross(B_-A,C-A); no=np.zeros_like(v); [np.add.at(no,f[:,i],fn) for i in(0,1,2)]; no/=np.linalg.norm(no,axis=1,keepdims=True)+1e-12; V,F,M,S,T_=[],[],[],[],[]; n=0
        for j in np.unique(k):
            q=f[k==j]; out=np.empty(q.size,np.uint32); r=np.zeros(1,np.float32); c=mo.simplify_with_attributes(out,q.astype(np.uint32).reshape(-1).copy(),v.astype(np.float32),no.astype(np.float32).copy(),np.full(3,.004,np.float32),target_index_count=0,target_error=err,options=mo.SIMPLIFY_ERROR_ABSOLUTE,result_error=r); q=out[:c].reshape(-1,3); u=np.unique(q); m=np.zeros(len(v),np.int64); m[u]=np.arange(len(u)); V.append(v[u]); F.append(m[q]+n); M.append(np.full(len(q),j)); S.append(sid[u]); T_.append(tn[u]); n+=len(u)
        if s.CV: cv=np.concatenate(s.CV); cf=np.array(s.CF).reshape(-1,3); V.append(cv); F.append(cf+n); M.append(np.full(len(cf),2)); S.append(np.zeros(len(cv))); T_.append(np.zeros(len(cv)))
        sid=np.concatenate(S).astype(np.float32); return dict(v=np.concatenate(V).astype(np.float32),f=np.concatenate(F).astype(np.int32),m=np.concatenate(M).astype(np.int32),sid=sid,tone=np.concatenate(T_).astype(np.float32),a=((sid*.61803)%1.).astype(np.float32))
def along(P):
    """a wall over a plan: P from left to right as one sees it from outside"""
    P=np.asarray(P,float); d=np.diff(P,axis=0); l=np.linalg.norm(d,axis=1); L=np.r_[0,np.cumsum(l)]; d=d/l[:,None]; N=np.stack([d[:,1],-d[:,0]],1)
    def f(u,v):
        u,v=np.broadcast_arrays(np.asarray(u,float),np.asarray(v,float)); k=np.clip(np.searchsorted(L,u,side='right')-1,0,len(d)-1); p=P[k]+d[k]*(u-L[k])[...,None]; n=N[k]
        for j in range(1,len(d)): n=np.where((np.abs(u-L[j])<1e-6)[...,None],N[j-1]+N[j],n)
        return np.concatenate([p,v[...,None]],-1),np.concatenate([n,0*v[...,None]],-1)
    f.L=L; return f
def courses(s,f,a,b,rows,corners=(),gaps=(),lo=.42,hi=.95,boss=.04,keep=None,wob=.010):
    """rows of stones from a to b, corner stones around the corners, nothing in the gaps"""
    for i,(z0,z1) in enumerate(zip(rows[:-1],rows[1:])):
        q=sorted([(g0,g1,None) for g0,g1 in gaps]+[((c-.30,c+.54,c) if (i+k)%2 else (c-.54,c+.30,c)) for k,c in enumerate(corners)]); x=a
        for p,e,c in q+[(b,b,None)]:
            if p-x>.05:
                t=s.cuts(x,p,lo,hi,off=.45*(i%2)) if p-x>lo*1.3 else np.array([x,p]); n=len(t); sh=[(0,0)]+[tuple(s.g.normal(0,wob,2)) for _ in range(n-2)]+[(0,0)]
                for j in range(n-1):
                    if keep is None or keep((t[j]+t[j+1])/2,z1): s.emit(f,((t[j]+sh[j][0],z0),(t[j+1]+sh[j+1][0],z0),(t[j+1]+sh[j+1][1],z1),(t[j]+sh[j][1],z1)),boss=boss)
            if c is not None and (keep is None or keep(c,z1)): s.emit(f,((p,z0),(e,z0),(e,z1),(p,z1)),corner=c,boss=boss)
            x=max(x,e)
def slabs(s,a,b,lo,hi,y0,y1,z0,z1,r=.014,boss=.004,cell=.08,gap=.004,jit=.002,kind=1):
    x=s.cuts(a,b,lo,hi,off=.45); g=s.g
    for p,q in zip(x[:-1],x[1:]): box(s,p+gap,q-gap,y0+g.normal(0,jit),y1+g.normal(0,jit),z0,z1+g.normal(0,jit*.6),r=r,kind=kind,boss=boss,cell=cell)
def frame_(R,t): R=np.asarray(R,float); t=np.asarray(t,float); return lambda v:v@R.T+t
def stair(s,x0,x1,y,z,n,rise,tread,sg=-1,lo=.7,hi=1.3,drop=.10):
    """steps of dressed blocks that go down towards sg*y, the first top at z"""
    for k in range(n):
        a,b=y+sg*k*tread,y+sg*((k+1)*tread+.03); slabs(s,x0,x1,lo,hi,min(a,b),max(a,b),z-k*rise-rise-drop,z-k*rise,r=.014,boss=.006,cell=.07)
def ruedi(s):
    e=.05; X,Y=RX+e,RY+e; f=along([(-X,-Y),(X,-Y),(X,Y),(-X,Y),(-X,-Y)]); L=f.L; d0=X+RDX-RDW/2-.14; d1=X+RDX+RDW/2+.14; courses(s,f,0,L[-1],(-.45,-.08,.24),corners=list(L[1:4]),gaps=[(d0,d1)],lo=.38,hi=.80,boss=.045)
    for a,b,p,q,ax in((-X-.03,d0-X,-Y-.02,-Y+.16,0),(d1-X,X+.03,-Y-.02,-Y+.16,0),(-X-.03,X+.03,Y-.16,Y+.02,0),(-Y+.17,Y-.17,-X-.02,-X+.16,1),(-Y+.17,Y-.17,X-.16,X+.02,1)):          # the flat course on top
        s.mark(); slabs(s,a,b,.7,1.3,p,q,.24,.325,r=.016,boss=.004,cell=.07)
        if ax: s.move(lambda v:np.stack([v[:,1],v[:,0],v[:,2]],1)); s.F[s.f0:]=[t[:,::-1] for t in s.F[s.f0:]]
    # landing and step before the door
    box(s,RDX-.88,RDX+.02,-RY-1.15,-RY+.02,-.10,RF-.02,r=.02,boss=.006,cell=.07); box(s,RDX+.026,RDX+.88,-RY-1.15,-RY+.02,-.10,RF-.021,r=.02,boss=.006,cell=.07); slabs(s,RDX-.88,RDX+.88,.8,1.1,-RY-1.50,-RY-1.13,-.12,.158,r=.016,boss=.006,cell=.07); box(s,RDX-RDW/2-.02,RDX+RDW/2+.02,-RY-.03,-RY+RT-.10,-.1,RF-.004,r=.01,boss=.003,cell=.07)
    # flat stones of the path
    y=-5.24; i=0
    while y>-5.72: 
        h=.24; x=RDX-.62
        while x<RDX+.55: w=s.g.uniform(.34,.62); zz=float(ground('ruedi',x+w/2,y-h/2)); box(s,x+.012,min(x+w,RDX+.66)-.012,y-h+.012,y-.012,zz-.08,zz+.022+s.g.normal(0,.004),r=.02,boss=.010,cell=.06); x+=w
        y-=h
    z=float(ground('ruedi',RDX,-5.72))+.02; n=RST['n']; stair(s,RST['x0'],RST['x1'],RST['y'],z,n,RST['rise'],RST['tread'],drop=.16)
    for x0,x1 in((RST['x0']-.30,RST['x0']),(RST['x1'],RST['x1']+.30)):                   # cheeks of the steps
        for k in range(4): y1=RST['y']+.05-k*.52; zz=z-(max(k-.15,0)*.52)/RST['tread']*RST['rise']+.06; box(s,x0+.004,x1-.004,y1-.516,y1,zz-.75,zz+s.g.normal(0,.006),r=.03,boss=.016,cell=.06)
    y=RST['y']-n*RST['tread']-.02; i=0
    while y>-10.4:                                                                    # stepping stones to the road
        w,h=s.g.uniform(.55,.80),s.g.uniform(.38,.50); x=RDX+s.g.normal(0,.07); zz=float(ground('ruedi',x,y-h/2)); box(s,x-w/2,x+w/2,y-h,y,zz-.10,zz+.03,r=.035,boss=.016,cell=.05); y-=h+s.g.uniform(.12,.20)
def low(s,name,P,h,over=.14,T=.34,dz=.0,slab=(.6,1.1),step=.9,boss=.05):
    """a low wall over a line on the slope: pieces that step down with the ground, both faces, slabs on top"""
    P=np.asarray(P,float); d=np.diff(P,axis=0); l=np.linalg.norm(d,axis=1)
    for a,b,L in zip(P[:-1],P[1:],l):
        u=(b-a)/L; nn=np.array([u[1],-u[0]]); c=s.cuts(0,L,step*.8,step*1.2)
        for t0,t1 in zip(c[:-1],c[1:]):
            m=a+u*(t0+t1)/2; zz=ground(name,*(np.stack([a+u*t for t in(t0,t1)]+[a+u*t0+nn*T,a+u*t1+nn*T],1))); top=float(np.mean(zz))+h; lo=float(zz.min())-.18; n=max(int(round((top-over-lo)/.17)),1); rows=np.linspace(lo,top-over,n+1); F_=lambda p,q:along([p,q])
            for p,q in((a+u*t0+nn*T/2,a+u*t1+nn*T/2),(a+u*t1-nn*T/2,a+u*t0-nn*T/2)): f=F_(p,q); courses(s,f,0,f.L[-1],rows,lo=.26,hi=.62,boss=boss)
            for sg,p in((-1,a+u*t0),(1,a+u*t1)): q0,q1=(p-nn*T/2,p+nn*T/2); q0,q1=(q0,q1) if sg<0 else (q1,q0); f=F_(q0,q1); courses(s,f,0,T,rows,lo=.3,hi=.6,boss=.02)
            s.mark(); box(s,-(t1-t0)/2-.0,(t1-t0)/2-.006,-T/2-.05,T/2+.05,top-over,top+s.g.normal(0,.006),r=.03,boss=.014,cell=.06); s.move(frame_(np.stack([[*u,0],[-u[1],u[0],0],[0,0,1.]],1),[*m,0]))
def grave(s):
    low(s,'grave',[(-2.75,2.05),(5.35,2.05),(5.35,-2.2)],.62)
    for i,(x,w) in enumerate(GR):                                                     # edges of the plots, dressed granite, each a little out of level
        y0,y1=-1.55,.42; z=float(ground('grave',x,-.6)); t=.11; z1=z+.10; tl=s.g.normal(0,.012,2)
        for a,b,c,d in((x-w,x+w,y0,y0+t),(x-w,x-w+t,y0+t+.004,y1),(x+w-t,x+w,y0+t+.004,y1)): zz=float(ground('grave',(a+b)/2,(c+d)/2)); box(s,a,b,c,d,zz-.22,max(zz+.07,z1-.06)+tl[0]*(a-x)+tl[1]*c,r=.012,boss=.003,cell=.05)
def demir(s):
    e=.04; a,b,c,d=DX0-e,DX1+e,DY0-e,DY1+e; f=along([(a,c),(b,c),(b,d),(a,d),(a,c)]); L=f.L; dx=(-2.3-.62-a,-2.3+.62-a); courses(s,f,0,L[-1],(-.55,-.18,.10,.36),corners=list(L[1:4]),gaps=[dx],lo=.34,hi=.75,boss=.055)
    slabs(s,-3.15,-1.45,.8,1.2,DY0-1.0,DY0-.0,-.12,DF-.02,r=.02,boss=.007,cell=.07); slabs(s,-3.15,-1.45,.7,1.1,DY0-1.34,DY0-.98,-.14,.142,r=.016,boss=.007,cell=.07)
    y=DY0-1.42                                                                         # path to the foot bridge
    while y>BR['y0']+.25:
        x=-2.30+(-1.6+2.30)*(y-(DY0-1.4))/(BR['y0']-(DY0-1.4))-.60; h=s.g.uniform(.34,.44)
        for w in s.g.permutation([.42,.36,.44]): zz=float(ground('demir',x+w/2,y-h/2)); box(s,x+.014,x+w-.014,y-h+.014,y-.014,zz-.08,zz+.024,r=.03,boss=.012,cell=.05); x+=w
        y-=h
    for y0,sg in((BR['y0'],1),(BR['y1'],-1)):                                         # the stones on which the foot bridge lies
        zz=float(ground('demir',BR['x'],y0)); s.mark(); slabs(s,BR['x']-.95,BR['x']+.95,.8,1.1,y0-.30,y0+.30,zz-.55,zz-.20,r=.03,boss=.02,cell=.07)
    for x in np.linspace(NX0+.12,NX1-.12,3):                                          # under every post of the net shed
        for y in((NY0+.2,NY1-.2) if abs(x-(NX0+NX1)/2)>.1 else (NY1-.2,)): zz=float(ground('demir',x,y)); box(s,x-.17,x+.17,y-.17,y+.17,zz-.3,zz+.16,r=.03,boss=.015,cell=.05)
JOBS=dict(ruedi=(ruedi,3),grave=(grave,23),demir=(demir,31))
if __name__=='__main__':
    for n,(fn,sd) in JOBS.items():
        if len(sys.argv)>1 and n not in sys.argv[1:]: continue
        s=St(sd); fn(s); d=s.arrays(.0012); np.savez(GEO+n+'.npz',**d); print('%-6s stones %4d triangles %7d of %7d'%(n,len(s.V),len(d['f']),sum(len(q) for q in s.F)),d['v'].min(0).round(2),d['v'].max(0).round(2),flush=True)
