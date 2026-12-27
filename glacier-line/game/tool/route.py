"""finds the way for roads and paths over the real ground: slope limit, hairpins, little earthwork.   route.py  (writes roads.json)"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); from ways import *; import json; from math import gcd
CROSS=260.
@njit(cache=True)
def dijkstra(z,cs,bad,st,OX,OY,ANG,L,s0,s1,gmax,wt,we,g0,extra,OV,RM):
    """state = cell and direction of arrival; cs: side slope, bad: 0 free, 1 forbidden, 2 stream (may be crossed)"""
    h,w=z.shape; nd=len(OX); n=h*w*nd; D=np.full(n,1e18,np.float64); P=np.full(n,-1,np.int64); done=np.zeros(n,np.bool_); q=[(0.0,np.int64(0))]; q.pop()
    for k in range(nd): D[s0*nd+k]=0; heapq.heappush(q,(0.0,np.int64(s0*nd+k)))
    while q:
        d,i=heapq.heappop(q)
        if done[i]: continue
        done[i]=True; c=i//nd; k=i%nd
        if c==s1: 
            o=[i]
            while P[o[-1]]>=0: o.append(P[o[-1]])
            return np.array(o),d
        r,x=c//w,c%w
        for m in range(nd):
            t=abs(ANG[m]-ANG[k]); t=min(t,2*np.pi-t)
            if c!=s0 and t>min(1.2,2*np.arctan(min(L[m],L[k])/(2*RM))): continue
            rr,xx=r+OY[m],x+OX[m]
            if rr<1 or xx<1 or rr>=h-1 or xx>=w-1 or bad[rr,xx]==1: continue
            l=L[m]; dz=z[rr,xx]-z[r,x]; g=abs(dz)/l
            if g>gmax*3.: continue
            over=max(0.,g-gmax)/gmax
            e=0.; b=0; ns=max(abs(OX[m]),abs(OY[m])); ok=True; sl=0.
            for a in range(1,ns):
                f=a/ns; yy=r+OY[m]*f; xf=x+OX[m]*f; y0=int(yy); x0=int(xf); fy=yy-y0; fx=xf-x0; gz=(z[y0,x0]*(1-fx)+z[y0,x0+1]*fx)*(1-fy)+(z[y0+1,x0]*(1-fx)+z[y0+1,x0+1]*fx)*fy; e+=abs(gz-(z[r,x]+dz*f)); v=bad[int(yy+.5),int(xf+.5)]
                if v==1: ok=False; break
                if v==2: b+=1
                sl+=cs[int(yy+.5),int(xf+.5)]
            if not ok: continue
            sl=(sl+cs[rr,xx])/ns; cost=l*(1+.8*(g/g0)**2+1.1*(sl/.5)**2+OV*over*over+OV*.25*over+extra[rr,xx])+we*e/ns*l*.12+wt*(t/1.57)**2+(CROSS if b or bad[rr,xx]==2 else 0.); j=(rr*w+xx)*nd+m
            if d+cost<D[j]: D[j]=d+cost; P[j]=i; heapq.heappush(q,(d+cost,np.int64(j)))
    return np.zeros(0,np.int64),1e18
class Router:
    def __init__(s,G,x0,y0,x1,y1,st,block=(),R=5,low=1.,rm=11.,near=1):
        s.x0,s.y0,s.st=x0,y0,st; w,h=int((x1-x0)/st),int((y1-y0)/st); X,Y=np.meshgrid(x0+(np.arange(w)+.5)*st,y0+(np.arange(h)+.5)*st); u=np.linspace(-.33,.33,3)*st; z=sum(G(X+a,Y+b) for a in u for b in u)/9; s.z=z; g=np.hypot(np.gradient(z,axis=0),np.gradient(z,axis=1))/st; s.cs=np.minimum(g,3.); s.bad=np.zeros(z.shape,np.uint8); s.bad[z<low]=1
        B=np.load(V+'stream.npy'); from scipy.spatial import cKDTree; d,_=cKDTree(B[:,:2]).query(np.stack([X.ravel(),Y.ravel()],-1)); d=d.reshape(z.shape); s.bad[d<max(5.,st*.6)]=2; s.X,s.Y=X,Y; s.extra=2.5*np.clip((17-d)/9,0,1)
        for f in block: s.bad[f(X,Y)]=1
        o=[(a,b) for a in range(-R,R+1) for b in range(-R,R+1) if gcd(abs(a),abs(b))==1 and max(abs(a),abs(b))>=near]; s.rm=rm; s.O=np.array(o); s.A=np.arctan2(s.O[:,1],s.O[:,0]).astype(float); s.L=np.hypot(*s.O.T)*st
    def cell(s,p): return int((p[1]-s.y0)/s.st)*s.z.shape[1]+int((p[0]-s.x0)/s.st)
    def go(s,pts,gmax=.11,wt=30.,we=1.,g0=.08,ov=14.):
        out=[]
        for a,b in zip(pts[:-1],pts[1:]):
            i0,i1=s.cell(a),s.cell(b); s.bad.flat[i0]=0; s.bad.flat[i1]=0; o,d=dijkstra(s.z,s.cs,s.bad,s.st,s.O[:,0].astype(np.int64),s.O[:,1].astype(np.int64),s.A,s.L,i0,i1,gmax,wt,we,g0,s.extra,ov,s.rm)
            if not len(o): print('  no way',a,b); return None
            c=o[::-1]//len(s.O); w=s.z.shape[1]; q=np.stack([s.x0+(c%w+.5)*s.st,s.y0+(c//w+.5)*s.st],-1); out.append(q if not out else q[1:])
        q=np.vstack(out); q[0]=pts[0]; q[-1]=pts[-1]; return q
def flow(W,Rm,h=3.,lam=6.,w=None,it=60):
    """smooth line near the places W; every place keeps its position along the line, so legs of a hairpin never get mixed up. Bends tighter than Rm are opened"""
    W=np.asarray(W,float)[:,:2]; u=along(W); U=u[-1]; Q=np.arange(0,U+7,7.); Q=np.minimum(Q,U); Q=np.unique(Q); W=np.stack([np.interp(Q,u,W[:,a]) for a in(0,1)],-1); w0=np.ones(len(W)) if w is None else np.interp(Q,u,w); w0[0]=w0[-1]=60.; w=w0.copy(); S=Q.copy(); P=None; n=max(12,int(round(S[-1]/h))+1); best=None
    for t in range(it):
        L=S[-1]; n=max(12,int(round(L/h))+1); f=S/L*(n-1); k=np.minimum(f.astype(int),n-2); f=f-k; m=len(W); C=sp.csr_matrix((np.r_[1-f,f],(np.r_[np.arange(m),np.arange(m)],np.r_[k,k+1])),shape=(m,n)); D3=sp.diags([-1,3,-3,1],[0,1,2,3],shape=(n-3,n))/h**2.5; D2=sp.diags([1,-2,1],[0,1,2],shape=(n-2,n))/h**1.5*.06; K=sp.diags(w*lam*1e-6*49); A=(D3.T@D3+D2.T@D2*.02+C.T@K@C).tocsc(); P=np.stack([spsolve(A,C.T@(K@W[:,a])) for a in(0,1)],-1); s=along(P); S=s[k]*(1-f)+s[k+1]*f; r=1/np.maximum(np.abs(bends(P)),1e-6); r[:3]=r[-3:]=1e6; o=np.nonzero(r<Rm)[0]; off=np.hypot(*(C@P-W).T).max()
        if t>5 and not len(o): break
        if t>3 and len(o):
            d=np.abs(S[:,None]-s[o][None]).min(1); w[1:-1]*=np.where(d<4*Rm,.72,np.where(d<8*Rm,.9,1.))[1:-1]
    return resample(np.c_[P,np.zeros(len(P))],h)[:,:2],off
def fillet(W,h=2.,most=70.):
    """every corner of the found line becomes an arc, as wide as the two legs allow; the search has made sure that a car can drive each of them"""
    W=np.asarray(W,float)[:,:2]; W=W[np.r_[True,np.hypot(*np.diff(W,axis=0).T)>.5]]; d=np.diff(W,axis=0); L=np.hypot(*d.T); u=d/L[:,None]; o=[W[:1]]
    for i in range(1,len(W)-1):
        a,b=u[i-1],u[i]; t=np.arctan2(a[0]*b[1]-a[1]*b[0],a@b)
        if abs(t)<.02: o.append(W[i:i+1]); continue
        tl=.5*min(L[i-1],L[i]); r=min(tl/np.tan(abs(t)/2),most*3); tl=r*np.tan(abs(t)/2); p=W[i]-a*tl; n=np.array([-a[1],a[0]])*np.sign(t); c=p+n*r; m=max(2,int(r*abs(t)/h)+1); q=np.linspace(0,t,m); v=p-c; o.append(np.stack([c[0]+v[0]*np.cos(q)-v[1]*np.sin(q),c[1]+v[0]*np.sin(q)+v[1]*np.cos(q)],-1))
    o.append(W[-1:]); return np.vstack(o)
def side(G):
    """the side stream, laid on the ground"""
    R=resample(RAVINE,2.); R[:,2]=np.minimum.accumulate(np.minimum(R[:,2],G(R[:,0],R[:,1])))-1e-3*np.arange(len(R)); return R
def on(nm,p):
    """the place of a finished road nearest to p, with its height"""
    F=np.load(V+'way_%s.npz'%nm)['P']; i=int(np.argmin(np.hypot(*(F[:,:2]-np.asarray(p)[:2]).T))); return tuple(F[i])
def lay(G,W,G_,lam,h=3.,fixz=(None,None),L=36.,low=1.25,Rm=0.,w=None,over=0.):
    """smooth road through the found places: x, y, height, with slope limit"""
    if w is None: W=fillet(W)
    P,off=flow(W,Rm,h,lam,w); s=along(P); g=soft(s,G(P[:,0],P[:,1]).astype(float),15.); g=np.maximum(g,low); B=np.load(V+'stream.npy'); from scipy.spatial import cKDTree; R=side(G); kb,kr=cKDTree(B[:,:2]),cKDTree(R[:,:2]); d,i=kb.query(P); lift=np.where(d<9.,B[i,2]+2.5-over*2.5,-1e9); d,i=kr.query(P); lift=np.maximum(lift,np.where(d<6.,R[i,2]+1.6,-1e9)); g=np.maximum(g,lift); print('     moved by up to %.0f m'%off)
    for i,q in((0,fixz[0]),(len(s)-1,fixz[1])):
        if q is not None: g=np.clip(g,q-G_*np.abs(s-s[i]),q+G_*np.abs(s-s[i]))
    zz=soft(s,envelope(s,g,G_),L); 
    for i,q in((0,fixz[0]),(len(s)-1,fixz[1])):
        if q is not None: zz+=(q-zz[i])*np.exp(-np.abs(s-s[i])/25.)
    for _ in range(6):
        e=lift-zz; j=np.nonzero(e>.02)[0]
        if not len(j): break
        k=j[np.argmax(e[j])]; zz+=e[k]*np.exp(-((s-s[k])/70.)**2)
    return np.c_[P,zz]
def tell(nm,G,R):
    s=along(R); g=G(R[:,0],R[:,1]); sl=np.abs(np.gradient(R[:,2],s)); r=1/np.maximum(np.abs(bends(R[:,:2])),1e-6); e=R[:,2]-g; print('%-8s %5d m  height %d..%d  steepest %.1f %%  smallest radius %.0f  fill up to %.1f  cut up to %.1f  mean %.1f'%(nm,s[-1],R[:,2].min(),R[:,2].max(),100*sl.max(),r[3:-3].min(),e.max(),-e.min(),np.abs(e).mean()))
def rails():
    """the railway where it lies on the ground: no road may cross it there"""
    q=np.load(V+'rail.npz'); G=base2(); g=G(q['P'][:,0],q['P'][:,1]); on=(g-q['z']<9)&(g-q['z']>-7.); from scipy.spatial import cKDTree; k=cKDTree(q['P'][on]); return lambda X,Y:k.query(np.stack([X.ravel(),Y.ravel()],-1))[0].reshape(X.shape)<9.
def bank(G,x,z=5.,y=(3900,1500)):
    """place on the south shore at this x where the ground is z metres above the lake"""
    Y=np.arange(y[0],y[1],-2.); g=G(np.full(len(Y),float(x)),Y); w=g<.5; i=int(np.nonzero(w)[0][-1]) if w.any() else 0; j=i+int(np.argmax(g[i:]>z)); return float(x),float(Y[j])
def job(nm):
    G=base2(); t=time.time(); rb=rails(); vil=lambda X,Y:(X>-268)&(X<30)&(Y>2575)&(Y<2790); farm=lambda X,Y:inpoly(FARM,X,Y)>4
    if nm=='gorge':
        a=Router(G,-420,960,160,2600,8.,block=[rb,lambda X,Y:(X<-124)&(Y>2372)&(Y<2412)]); q=a.go([(-110,2550),(-96,1010)],.10,45.); a=Router(G,-360,500,60,1100,5.,block=[rb]+[(lambda X,Y,h=h:np.hypot(X-h[1],Y-h[2])<13) for h in VI.ALPH],near=2,R=4); f=np.array(T.ROAD)[::-1,:2]; f=f[int(np.argmin(np.hypot(f[:,0]+186,f[:,1]-519))):int(np.argmin(np.hypot(f[:,0]+190,f[:,1]-431)))+1]; q2=a.go([(-96,1010),(-120,634),(-246,560),(-197,533)],.12,6.,1.,.10,ov=60.); q=np.vstack([q[:-1],q2,f]); F=lay(G,q,.13,16.,Rm=9.,L=24.); k='road'
    if nm=='ridge':
        a=Router(G,-1700,1240,-280,3150,10.,block=[lambda X,Y:inpoly(VILLAGE,X,Y)>-30],low=2.); p0,p1=on('forest',(-1120,1330)),on('west',(-960,2960)); q=a.go([p0[:2],(-600,2080),p1[:2]],.115,18.,ov=60.); F=lay(G,q,.14,16.,h=2.5,fixz=(p0[2],p1[2]),Rm=8.,L=24.); k='track'
    if nm=='east':
        a=Router(G,-60,1700,3560,2900,10.,block=[vil],low=1.); a.extra+=.8*(np.maximum(a.z-9,0)/14)**2; q=a.go([(46,2872),bank(G,1100),bank(G,2200),bank(G,3400)],.08,30.); F=lay(G,q,.08,4.,fixz=(2.0,None),low=2.4,Rm=22.); k='road'
    if nm=='west':
        from skimage.measure import find_contours; x0,y0,x1,y1=-3560,2500,-250,3800; X,Y=np.meshgrid(np.arange(x0,x1,4.),np.arange(y0,y1,4.)); g=gaussian_filter(G(X,Y),2.2); c=max(find_contours(g,3.6),key=len); c=np.c_[x0+c[:,1]*4,y0+c[:,0]*4]; i0,i1=(int(np.argmin(np.hypot(*(c-p).T))) for p in((-300,2766),(-3480,3520))); c=c[min(i0,i1):max(i0,i1)+1]; c=c if i0<i1 else c[::-1]; q=np.vstack([[(-262,2762)],c[2::4]]); F=lay(G,q,.08,2.,Rm=24.,fixz=(2.0,None),low=2.6,L=60.); k='road'
    if nm=='forest':
        a=Router(G,-1500,300,-240,1700,10.,block=[farm],low=1.); a.bad[(a.z<333.8)&(a.X<-700)]=1; p0=on('gorge',(-266,640)); q=a.go([p0[:2],(-560,470),(-1130,760),(-1120,1330)],.13,18.,ov=60.); F=lay(G,q,.15,16.,h=2.,fixz=(p0[2],None),Rm=9.); k='track'
    if nm=='trail':                                                                # from the canyon road over the bench above the gorge down to the stream
        p0=on('gorge',(-108,606)); a=Router(G,-300,240,120,640,3.,block=[farm],low=1.,rm=2.,R=5); q=a.go([p0[:2],(-62,470),(-87,342)],.30,6.,.6,.2); b=Router(G,-130,250,20,370,2.,low=1.,rm=1.6,R=5); q2=b.go([(-87,342),(-48,303),(-17,262)],.28,2.,.6,.18,ov=30.); F=lay(G,np.vstack([q[:-1],q2]),.40,60.,h=1.,fixz=(p0[2],None),L=8.,Rm=1.6); k='path'
    if nm=='yard':                                                                 # from the yard of the farm to the trail
        p0,p1=on('gorge',(-190,431)),on('trail',(-122,397)); a=Router(G,-240,330,-60,480,2.,low=1.,rm=2.,R=5); q=a.go([p0[:2],p1[:2]],.26,5.,.6,.16); F=lay(G,q,.34,50.,h=1.,fixz=(p0[2],p1[2]),L=8.,Rm=1.6); k='path'
    if nm=='view':                                                                 # from the lake road along the stream, under the long viaduct, over the headland and over the railway tunnel to the rim of the canyon
        p0=on('east',(105,2378)); a=Router(G,-160,800,560,2440,5.,block=[rb],rm=2.,R=5); q=a.go([p0[:2],(64,2331),(62,2206),(20,2000),(66,1787),(205,1500),(140,1030)],.26,8.,.6,.16); F=lay(G,q,.36,40.,h=1.5,fixz=(p0[2],None),L=9.,Rm=1.6); k='path'
    if nm=='hill':                                                                # from the top of the canyon road down to the lake road east of the village
        L=np.load(V+'way_gorge.npz')['P']; p1=on('east',(116,2622)); a=Router(G,-150,2470,150,2680,4.,block=[lambda X,Y:(Y<2546)&(X<-104),vil],R=5); q=a.go([(-98,2552.6),p1[:2]],.105,6.,1.,.09,ov=40.); q=np.vstack([L[24:0:-6,:2],L[0,:2],q]); F=lay(G,q,.13,60.,h=2.,fixz=(L[24,2],p1[2]),Rm=16.,L=26.); i=int(np.argmin(np.hypot(*(F[:,:2]-L[0,:2]).T))); F=F[i:]; e=np.exp(-along(F)/9.)[:,None]; F=F+(L[0]-F[0])*e; k='road'
    if nm=='station':                                                              # from the canyon road to the square in front of the station
        p0=on('gorge',(-199,2482)); q=np.array([p0[:2],(-206,2466),(-212,2445),(-213,2424),(-213,2406)],float); F=lay(G,q,.09,60.,h=2.,fixz=(p0[2],26.35),Rm=14.,L=20.); k='road'
    if nm=='quay':                                                                 # the few metres between the village street and the lake road west: first on the street itself
        L=np.load(V+'way_west.npz')['P']; q=resample(np.c_[np.array(VI.LANES['water'][1],float),np.zeros(len(VI.LANES['water'][1]))],1.)[:,:2]+[DX,DY]; q=np.vstack([q[18:2:-4],L[0,:2]]); F=lay(G,q,.10,10.,h=.5,fixz=(None,L[0,2]),L=6.,Rm=8.); k='road'
    if nm=='fort':
        p0=on('forest',(-1040,882)); a=Router(G,-1190,800,-1010,960,4.); q=a.go([p0[:2],(-1112,868)],.30,6.,.6,.16); F=lay(G,q,.32,40.,h=1.5,fixz=(p0[2],None),L=8.,Rm=1.6); k='path'
    if nm=='shore':                                                                # on the other side of the lake: from the beach beside the boathouse to the chapel on the cape
        a=Router(G,-130,4190,160,4340,2.,block=[lambda X,Y:(X>88)&(X<103.4)&(Y<4256.5)],low=1.2,rm=2.,R=5); q=a.go([(105,4246),(102,4259.5),(-70,4243)],.28,4.,.6,.16); F=lay(G,q,.36,50.,h=1.,L=7.,Rm=1.6,low=1.1); k='path'
    if nm=='bay':
        a=Router(G,-860,4560,-640,4740,3.,low=1.); q=a.go([(-756,4643),(-764,4672)],.26,8.,.6,.14); F=lay(G,q,.30,40.,h=1.5,L=7.,Rm=1.6,low=.9); k='path'
    if nm=='corner':                                                                # from the lake street of the village into the lake road, one wide bend
        import village as VV; from scipy.interpolate import CubicSpline as CS; p=np.array(VV.LANES['water'][1],float)+[DX,DY]; c=CS(np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))],p,axis=0); a=np.arange(300,327.); A=c(a); B=np.load(V+'way_east.npz')['P']; s_=np.r_[0,np.cumsum(np.hypot(*np.diff(B[:,:2],axis=0).T))]; B=np.stack([np.interp(np.arange(22,60.),s_,B[:,k]) for k in range(3)],1)
        d0,d1=A[-1]-A[-3],B[2,:2]-B[0,:2]; d0,d1=d0/np.hypot(*d0),d1/np.hypot(*d1); u,w=np.linalg.solve(np.stack([d0,d1],1),B[0,:2]-A[-1]); t=min(u,w); h=np.arctan2(d0[0]*d1[1]-d0[1]*d1[0],d0@d1); r=t/np.tan(abs(h)/2); o=A[-1]+d0*(u-t); n=np.array([-d0[1],d0[0]])*np.sign(h); g=np.linspace(0,abs(h),200)[:,None]; arc=o+n*r+(-n*np.cos(g)+d0*np.sin(g))*r
        Q=np.r_[A,arc,B[:,:2]]; Q=Q[np.r_[True,np.hypot(*np.diff(Q,axis=0).T)>.02]]; l=np.r_[0,np.cumsum(np.hypot(*np.diff(Q,axis=0).T))]; l_=np.arange(0,l[-1],.25); Q=np.stack([np.interp(l_,l,Q[:,k]) for k in(0,1)],1); S=Q.copy()
        for _ in range(int(3.2/.25)**2): S[1:-1]=S[1:-1]*.5+(S[2:]+S[:-2])*.25
        i,j=int(np.argmin(np.hypot(*(Q-A[-1]).T))),int(np.argmin(np.hypot(*(Q-B[0,:2]).T))); k=np.arange(len(Q))*.25; e=np.minimum(k-k[i],k[j]-k); w=ss(0,7,e)[:,None]; S=(Q*(1-w)+S*w)[i:j+1]; q=np.load(V.replace('game/valley/','geo/')+'vil.npz',allow_pickle=True)['v']; z=np.load(V+'vil_z.npy'); z0=float(np.median(z[np.hypot(q[...,0]+DX-A[-1,0],q[...,1]+DY-A[-1,1])<1.6])); l=np.r_[0,np.cumsum(np.hypot(*np.diff(S,axis=0).T))]; F=np.c_[S,CS([0,l[-1]],[z0,B[0,2]],bc_type=((1,0.),(1,float((B[3,2]-B[0,2])/3))))(l)][::4]; F=np.r_[F[:-1],np.r_[S[-1],B[0,2]][None]]; q=A; k='road'
    tell(nm,G,F); print('   ',nm,round(time.time()-t,1),'s',flush=True); np.savez(V+'way_%s.npz'%nm,P=F,kind=k,raw=q)
def tryjob(nm):
    try: job(nm)
    except Exception as e: print('FAILED',nm,repr(e)[:300],flush=True)
WAYS=('gorge','ridge','east','west','forest','trail','yard','view','hill','station','quay','fort','shore','bay','corner')
if __name__=='__main__':
    if sys.argv[1]=='all':
        import multiprocessing as mp; dijkstra(np.zeros((4,4)),np.zeros((4,4)),np.zeros((4,4),np.uint8),1.,np.array([1]),np.array([0]),np.array([0.]),np.array([1.]),5,6,.1,1.,1.,.1,np.zeros((4,4)),14.,9.)
        todo=WAYS if len(sys.argv)<3 else sys.argv[2:]
        with mp.get_context('fork').Pool(4) as p:
            for r in((n for n in todo if n not in('forest','ridge')),(n for n in todo if n=='forest'),(n for n in todo if n=='ridge')): p.map(tryjob,list(r),chunksize=1)
    elif sys.argv[1]!='map': job(sys.argv[1])
    import landmap as M,PIL.Image as I; G=base2(); C=dict(road=(255,120,0),track=(170,90,20),path=(255,240,0)); L=[(np.load(V+'stream.npy'),(0,60,255),1),(np.load(V+'rail.npz')['P'],(220,0,0),2)]+[(np.array(q[1])+[DX,DY],(120,0,120),1) for q in VI.LANES.values()]+[(T.ROAD,(120,0,120),1)]
    import os
    for nm in WAYS:
        if os.path.exists(V+'way_%s.npz'%nm): q=np.load(V+'way_%s.npz'%nm); L.append((q['raw'],(255,255,255),1)); L.append((q['P'],C[str(q['kind'])],2 if str(q['kind'])!='path' else 1))
    im,_=M.draw(G,-3560,200,3560,3800,.215,L,step=500,num=False,every=50); I.fromarray(im).save(DEM+'w_all.jpg',quality=90); im,_=M.draw(G,-420,1750,1000,2900,1.05,L); I.fromarray(im).save(DEM+'w_v.jpg',quality=90); im,_=M.draw(G,-420,200,420,1300,1.3,L); I.fromarray(im).save(DEM+'w_g.jpg',quality=90); im,_=M.draw(G,-1500,1200,-250,3100,.75,L); I.fromarray(im).save(DEM+'w_r.jpg',quality=90); im,_=M.draw(G,-330,560,60,1150,2.4,L,step=50); I.fromarray(im).save(DEM+'w_h.jpg',quality=90)
