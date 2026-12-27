"""finds the way for roads and paths over the real ground: slope limit, hairpins, little earthwork.   route.py  (writes roads.json)"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); from ways import *; import json; from math import gcd
CROSS=260.
@njit(cache=True)
def dijkstra(z,cs,bad,st,OX,OY,ANG,L,s0,s1,gmax,wt,we,g0,extra):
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
            if c!=s0 and t>2.3: continue
            rr,xx=r+OY[m],x+OX[m]
            if rr<1 or xx<1 or rr>=h-1 or xx>=w-1 or bad[rr,xx]==1: continue
            l=L[m]; dz=z[rr,xx]-z[r,x]; g=abs(dz)/l
            if g>gmax*2.: continue
            over=max(0.,g-gmax)/gmax
            e=0.; b=0; ns=max(abs(OX[m]),abs(OY[m])); ok=True; sl=0.
            for a in range(1,ns):
                f=a/ns; yy=r+OY[m]*f; xf=x+OX[m]*f; y0=int(yy); x0=int(xf); fy=yy-y0; fx=xf-x0; gz=(z[y0,x0]*(1-fx)+z[y0,x0+1]*fx)*(1-fy)+(z[y0+1,x0]*(1-fx)+z[y0+1,x0+1]*fx)*fy; e+=abs(gz-(z[r,x]+dz*f)); v=bad[int(yy+.5),int(xf+.5)]
                if v==1: ok=False; break
                if v==2: b+=1
                sl+=cs[int(yy+.5),int(xf+.5)]
            if not ok: continue
            sl=(sl+cs[rr,xx])/ns; cost=l*(1+.8*(g/g0)**2+1.1*(sl/.5)**2+14*over*over+3*over+extra[rr,xx])+we*e/ns*l*.12+wt*(t/1.57)**2+(CROSS if b or bad[rr,xx]==2 else 0.); j=(rr*w+xx)*nd+m
            if d+cost<D[j]: D[j]=d+cost; P[j]=i; heapq.heappush(q,(d+cost,np.int64(j)))
    return np.zeros(0,np.int64),1e18
class Router:
    def __init__(s,G,x0,y0,x1,y1,st,block=(),R=5,low=1.):
        s.x0,s.y0,s.st=x0,y0,st; w,h=int((x1-x0)/st),int((y1-y0)/st); X,Y=np.meshgrid(x0+(np.arange(w)+.5)*st,y0+(np.arange(h)+.5)*st); u=np.linspace(-.33,.33,3)*st; z=sum(G(X+a,Y+b) for a in u for b in u)/9; s.z=z; g=np.hypot(np.gradient(z,axis=0),np.gradient(z,axis=1))/st; s.cs=np.minimum(g,3.); s.bad=np.zeros(z.shape,np.uint8); s.bad[z<low]=1
        B=np.load(V+'stream.npy'); from scipy.spatial import cKDTree; d,_=cKDTree(B[:,:2]).query(np.stack([X.ravel(),Y.ravel()],-1)); d=d.reshape(z.shape); s.bad[d<max(5.,st*.6)]=2; s.X,s.Y=X,Y; s.extra=2.5*np.clip((17-d)/9,0,1)
        for f in block: s.bad[f(X,Y)]=1
        o=[(a,b) for a in range(-R,R+1) for b in range(-R,R+1) if gcd(abs(a),abs(b))==1]; s.O=np.array(o); s.A=np.arctan2(s.O[:,1],s.O[:,0]).astype(float); s.L=np.hypot(*s.O.T)*st
    def cell(s,p): return int((p[1]-s.y0)/s.st)*s.z.shape[1]+int((p[0]-s.x0)/s.st)
    def go(s,pts,gmax=.11,wt=30.,we=1.,g0=.08):
        out=[]
        for a,b in zip(pts[:-1],pts[1:]):
            i0,i1=s.cell(a),s.cell(b); s.bad.flat[i0]=0; s.bad.flat[i1]=0; o,d=dijkstra(s.z,s.cs,s.bad,s.st,s.O[:,0].astype(np.int64),s.O[:,1].astype(np.int64),s.A,s.L,i0,i1,gmax,wt,we,g0,s.extra)
            if not len(o): print('  no way',a,b); return None
            c=o[::-1]//len(s.O); w=s.z.shape[1]; q=np.stack([s.x0+(c%w+.5)*s.st,s.y0+(c//w+.5)*s.st],-1); out.append(q if not out else q[1:])
        q=np.vstack(out); q[0]=pts[0]; q[-1]=pts[-1]; return q
def lay(G,W,G_,lam,h=3.,fixz=(None,None),L=36.,low=1.25,Rm=0.):
    """smooth road through the found places: x, y, height, with slope limit"""
    w=np.ones(len(W)); w[0]=w[-1]=6.; P=curve(W,lam,h,w=w)
    for _ in range(14):                                                                 # where the bend is too tight the places around it pull less
        r=1/np.maximum(np.abs(bends(P)),1e-6); b=np.nonzero(r[4:-4]<Rm)[0]+4
        if not len(b): break
        for i in range(1,len(W)-1): d=np.hypot(*(P[b]-W[i]).T).min(); w[i]*=.62 if d<30 else (.85 if d<60 else 1.)
        P=curve(W,lam,h,w=w)
    s=along(P); g=soft(s,G(P[:,0],P[:,1]).astype(float),15.); g=np.maximum(g,low)
    for i,q in((0,fixz[0]),(len(s)-1,fixz[1])):
        if q is not None: g=np.clip(g,q-G_*np.abs(s-s[i]),q+G_*np.abs(s-s[i]))
    zz=soft(s,envelope(s,g,G_),L); 
    for i,q in((0,fixz[0]),(len(s)-1,fixz[1])):
        if q is not None: zz+=(q-zz[i])*np.exp(-np.abs(s-s[i])/25.)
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
        a=Router(G,-420,560,160,2600,8.,block=[rb,lambda X,Y:(X<-124)&(Y>2372)&(Y<2412)]); q=a.go([(-110,2550),(-78,636)],.10,45.); F=lay(G,q,.11,14.,fixz=(None,None),Rm=8.); k='road'
    if nm=='east':
        a=Router(G,-60,1700,3560,2900,10.,block=[vil],low=1.); a.extra+=.8*(np.maximum(a.z-9,0)/14)**2; q=a.go([(46,2872),bank(G,1100),bank(G,2200),bank(G,3400)],.08,30.); F=lay(G,q,.08,5.,fixz=(2.0,None),low=2.4,Rm=16.); k='road'
    if nm=='west':
        from skimage.measure import find_contours; x0,y0,x1,y1=-3560,2500,-250,3800; X,Y=np.meshgrid(np.arange(x0,x1,4.),np.arange(y0,y1,4.)); g=gaussian_filter(G(X,Y),2.2); c=max(find_contours(g,3.6),key=len); c=np.c_[x0+c[:,1]*4,y0+c[:,0]*4]; i0,i1=(int(np.argmin(np.hypot(*(c-p).T))) for p in((-300,2766),(-3480,3520))); c=c[min(i0,i1):max(i0,i1)+1]; c=c if i0<i1 else c[::-1]; q=np.vstack([[(-262,2762)],c[2::4]]); F=lay(G,q,.08,.35,fixz=(2.0,None),low=2.6,L=60.); k='road'
    if nm=='forest':
        a=Router(G,-1500,200,-180,1700,10.,block=[farm],low=1.); a.bad[(a.z<333.8)&(a.X<-700)]=1; q=a.go([(-262,362),(-560,470),(-1130,760),(-1120,1330)],.15,30.); F=lay(G,q,.17,10.,h=2.,Rm=9.); k='track'
    if nm=='trail':
        a=Router(G,-300,240,120,640,4.,block=[farm],low=1.); q=a.go([(-108,606),(-62,470),(-17,262)],.32,8.,.6,.2); F=lay(G,q,.42,60.,h=1.5,L=9.); k='path'
    if nm=='view':
        a=Router(G,-160,800,560,2420,6.,block=[lambda X,Y:rb(X,Y)&(np.hypot(X-150,Y-1905)>26)]); q=a.go([(-70,2330),(62,2206),(20,2000),(150,1905),(205,1500),(140,1030)],.26,8.,.6,.16); F=lay(G,q,.36,40.,h=1.5,L=9.); k='path'
    tell(nm,G,F); print('   ',nm,round(time.time()-t,1),'s',flush=True); np.savez(V+'way_%s.npz'%nm,P=F,kind=k,raw=q)
WAYS=('gorge','east','west','forest','trail','view')
if __name__=='__main__':
    if sys.argv[1]=='all':
        import multiprocessing as mp; dijkstra(np.zeros((4,4)),np.zeros((4,4)),np.zeros((4,4),np.uint8),1.,np.array([1]),np.array([0]),np.array([0.]),np.array([1.]),5,6,.1,1.,1.,.1,np.zeros((4,4)))
        with mp.get_context('fork').Pool(4) as p: p.map(job,WAYS[:-1] if len(sys.argv)<3 else sys.argv[2:],chunksize=1)
    elif sys.argv[1]!='map': job(sys.argv[1])
    import landmap as M,PIL.Image as I; G=base2(); C=dict(road=(255,120,0),track=(170,90,20),path=(255,240,0)); L=[(np.load(V+'stream.npy'),(0,60,255),1),(np.load(V+'rail.npz')['P'],(220,0,0),2)]+[(np.array(q[1])+[DX,DY],(120,0,120),1) for q in VI.LANES.values()]+[(T.ROAD,(120,0,120),1)]
    import os
    for nm in WAYS:
        if os.path.exists(V+'way_%s.npz'%nm): q=np.load(V+'way_%s.npz'%nm); L.append((q['P'],C[str(q['kind'])],2 if str(q['kind'])!='path' else 1))
    im,_=M.draw(G,-3560,200,3560,3800,.215,L,step=500,num=False,every=50); I.fromarray(im).save(DEM+'w_all.jpg',quality=90); im,_=M.draw(G,-420,1750,1000,2900,1.05,L); I.fromarray(im).save(DEM+'w_v.jpg',quality=90); im,_=M.draw(G,-420,200,420,1300,1.3,L); I.fromarray(im).save(DEM+'w_g.jpg',quality=90)
