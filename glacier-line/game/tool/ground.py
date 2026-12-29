"""the finished ground: the bent scan with railway, roads and paths cut in, painted with eight layers.
ground.py cover | crags | cuts | village | kerbs (after st_quay) | lines | look x0 y0 x1 y1 step out.jpg"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); from route import *; from scipy.spatial import cKDTree; from scipy.ndimage import spline_filter,binary_closing,binary_opening
GEO=W0+'b3d/geo/'; NAMES=('lane','quay','rock','gravel','mead','path','edge','wet')
class Soft(Grid):
    """grid read with smooth curves instead of flat facets"""
    def __init__(s,a,x0,y0,st): super().__init__(a,x0,y0,st); s.a=np.ascontiguousarray(spline_filter(s.a,3,output=np.float32))
    def __call__(s,x,y,order=3): return super().__call__(x,y,3)
class Fine:
    """the scan as fine as there is one (1 m near the roads, 2 m elsewhere); water always from the 2 m map with its lake floor"""
    def __init__(s):
        s.S=Soft(np.load(V+'scan2.npy'),-3600,-2600,2.); q=np.load(V+'lakes2.npz'); w=q['big']|q['tarn']; s.L=Grid(np.minimum(distance_transform_edt(~w)*2,60),-3600,-2600,2.)
        s.G=[Soft(np.load(DEM+f+'.npy'),x,y,1.) for f,x,y in(('r1',-1400,-900),('r1w',-3600,2800),('r1e',1400,1700),('r1n',-1400,3200))]
    def __call__(s,x,y):
        h=s.S(x,y); l=ss(1.5,6.,s.L(x,y))
        for g in s.G:
            H,W=g.a.shape; e=np.minimum.reduce([x-g.x0,g.x0+W*g.st-x,y-g.y0,g.y0+H*g.st-y]); k=ss(3,14,e)*l; m=k>0
            if m.any(): h[m]=h[m]*(1-k[m])+g(x[m],y[m])*k[m]
        return h
class Line:
    """a road or the railway: for any point the place along it, the distance to its right and its height"""
    def __init__(s,P,hw,h=.5,x=None):
        P=np.asarray(P,float); L=along(P)[-1]; from scipy.interpolate import CubicSpline; n=int(L/h)+1; S=np.linspace(0,L,n); s.h=S[1]; s.P=CubicSpline(along(P),P)(S); s.s=S; t=np.gradient(s.P[:,:2],axis=0); s.t=t/np.linalg.norm(t,axis=1,keepdims=True); s.k=cKDTree(s.P[:,:2]); s.hw=np.full(n,float(hw)); s.on=np.ones(n,bool); s.wall=np.zeros((2,n),bool); s.cut=np.full((2,n),1.15); s.fill=np.full((2,n),.67); s.x=None if x is None else np.interp(S,along(P),x); s.cs=np.zeros(n); s.ext=np.zeros((2,n)); s.calm=np.ones(n)
    def near(s,x,y,far,on=False):
        """on: only the parts that lie on the ground (the railway crosses over its own tunnel). Nothing beyond the end of such a part"""
        if on and not hasattr(s,'kon'): s.io=np.flatnonzero(s.on); s.kon=cKDTree(s.P[s.io,:2]); e=np.r_[True,s.on,True]; s.ea,s.eb=s.on&~e[:-2],s.on&~e[2:]
        d,i=(s.kon if on else s.k).query(np.stack([x,y],-1),distance_upper_bound=far); ok=np.isfinite(d); i=np.where(ok,i,0); i=s.io[i] if on else i; qx,qy=x-s.P[i,0],y-s.P[i,1]; tx,ty=s.t[i].T; a=qx*tx+qy*ty; r=qx*ty-qy*tx; end=((i==0)&(a<0))|((i==len(s.s)-1)&(a>0)); u=s.s[i]+np.clip(a,-s.h,s.h)
        for m,sg,e_ in getattr(s,'inside',()): c=ok&(np.abs(u-e_)<45); c[c]=m.near(x[c],y[c],far+60.)[2]*sg<=0; ok=ok&~c      # near its mouth nothing of a side road lies beyond the middle of the road it opens into
        if on: ok=ok&~((s.ea[i]&(a<-s.h/2))|(s.eb[i]&(a>s.h/2)))
        return ok,np.clip(u,0,s.s[-1]),np.where(end,np.copysign(np.where(ok,d,1e9),r),r),np.interp(u,s.s,s.P[:,2])
    def right(s): return np.stack([s.t[:,1],-s.t[:,0]],-1)
    def melt(s,x,y,z):
        """near its mouth a side road takes over the height of the road it opens into, wherever it comes close to that road"""
        m=getattr(s,'into',None)
        if m is None: return z
        c=np.hypot(x-s.at[0],y-s.at[1])<34.
        if c.any(): z=np.array(z,float); ok,u,r,q=m.near(x[c],y[c],14.); w=np.interp(u,m.s,m.hw); q=q+np.interp(u,m.s,m.cs)*np.clip(r,-w,w); k=np.where(ok,1-ss(.3,5.5,np.abs(r)-w),0.); z[c]=z[c]*(1-k)+q*k
        return z
    def rim(s,x,y,in_=0.):
        """distance to the rim, negative on the road"""
        ok,u,r,_=s.near(x,y,40.); return np.where(ok,np.abs(r)-np.interp(u,s.s,s.hw)+in_,40.)
def runs(m,gap=1):
    i=np.nonzero(m)[0]; return [] if not len(i) else [(int(a[0]),int(a[-1])) for a in np.split(i,np.nonzero(np.diff(i)>gap)[0]+1)]
def clean(m,h,fill,drop):
    """closes short gaps and removes short pieces (metres)"""
    f,d=int(fill/h),int(drop/h); m=np.pad(m,f+d+2,mode='edge'); m=binary_closing(m,np.ones(f+1)); m=binary_opening(m,np.ones(d+1)); return m[f+d+2:-(f+d+2)]
# railway, x = metres downhill from the tunnel mouth at the bridge: tunnels, and where it stands on arches
TUNNEL=[(-1500,-1252),(-1037,-954),(-568,-445),(0,836),(931,1072),(1149,1511),(1541,1571),(1726,1808),(2788,3522),(3653,3691),(4548,5000)]
BRIDGE=[(-1184,-1132),(-845,-745),(-627,-587),(-317,-261),(-136,0),(1095,1126),(2230,2262),(2333,2372),(3540,3631),(3960,4081),(4184,4431)]
OLD=(-196,3)                                                                   # built stone by stone already
# side roads: (what is at the start, what is at the end).  through: another road goes on there; mouth: it opens into the other road, whose surface it follows
JOIN=dict(gorge=(('through',),None),hill=(('through',),('mouth','east')),station=(('mouth','gorge'),None),west=(('through',),None),quay=(None,('through',)),corner=(None,('through',)),forest=(('mouth','gorge'),None),ridge=(None,('mouth','west'))); SIDE=('hill','station'); START=dict(east=22.)          # the lake road begins where the bend 'corner' ends; its metres stay as they are
class Plot:
    """level ground for a building: middle, turn of its long side in degrees, half length, half depth, height (None: as the ground is), slope of the bank above and below it (0: nothing is filled up), what lies on it"""
    def __init__(s,nm,x,y,turn,hu,hv,z,cut=1.15,fill=.6,top='mead'): s.nm,s.x,s.y,s.turn,s.hu,s.hv,s.z,s.cut,s.fill,s.top=nm,x,y,turn,hu,hv,z,cut,fill,top; t=np.radians(turn); s.u=np.array([np.cos(t),np.sin(t)]); s.v=np.array([-np.sin(t),np.cos(t)])
    def local(s,x,y): return (x-s.x)*s.u[0]+(y-s.y)*s.u[1],(x-s.x)*s.v[0]+(y-s.y)*s.v[1]
    def off(s,x,y): u,v=s.local(x,y); return np.hypot(np.maximum(np.abs(u)-s.hu,0),np.maximum(np.abs(v)-s.hv,0))
    def signed(s,x,y): u,v=s.local(x,y); a,b=np.abs(u)-s.hu,np.abs(v)-s.hv; return np.hypot(np.maximum(a,0),np.maximum(b,0))+np.minimum(np.maximum(a,b),0)
    def world(s,u,v): return s.x+s.u[0]*u+s.v[0]*v,s.y+s.u[1]*u+s.v[1]*v
    def lay(s,h,x,y,n=0.):
        """the ground with this place in it, and the distance to its rim"""
        a=s.off(x,y); q=1+n*.5; m=a<40; hi=s.z+np.maximum(a-.3,0)*s.cut*q; h=np.where(m&(h>hi-.5),smin(h,hi,.7*ss(0,1.6,a)+1e-6),h)
        if s.fill: lo=s.z-np.maximum(a-.3,0)*s.fill*q; h=np.where(m&(h<lo+.5),smax(h,lo,.7*ss(0,1.6,a)+1e-6),h); return np.where(a<=0,s.z,h),a
        return np.where(a<=0,np.minimum(h,s.z),h),a
    def points(s,st=1.5): u,v=np.meshgrid(np.linspace(-s.hu,s.hu,max(int(2*s.hu/st),1)+1),np.linspace(-s.hv,s.hv,max(int(2*s.hv/st),1)+1)); return np.stack(s.world(u.ravel(),v.ravel()),-1)
def beside(l,at,side,gap,L,D):
    """middle and turn of a plot beside a road; side 1: on the right of somebody who comes from its start"""
    i=int(np.argmin(np.abs(l.s-at))); t=l.t[i]; r=np.array([t[1],-t[0]])*side; p=l.P[i,:2]+r*(gap+D/2); a=np.degrees(np.arctan2(-t[1],-t[0]) if side>0 else np.arctan2(t[1],t[0])); return p[0],p[1],a,L/2,D/2,float(l.P[i,2])                      # its front looks to the road: the road lies at -v
def plots(N,G):
    b=lambda nm,way,at,side,gap,L,D,up,**k:(lambda q:Plot(nm,*q[:5],q[5]+up,**k))(beside(N.ways[way],at,side,gap,L,D))
    P=[Plot('station',-215.05,2403.2,-2.,26.,11.2,26.35,top='lane'),Plot('hotel',-295.,2791.3,-17.,22.,8.5,2.6,fill=.5,top='gravel'),b('ruedi','east',2151,1,5.,15.,11.,1.2),b('demir','east',1134,1,9.,15.,11.,.6),Plot('fort',-1118.,862.,20.,5.,4.2,None,top='gravel'),Plot('chapel',-79.,4241.,-20.,6.5,5.,None),Plot('farm2',-769.,4680.,0.,12.,6.5,None),Plot('boathouse',96.,4247.5,0.,4.3,5.6,.45,cut=3.5,fill=0,top='gravel'),Plot('bees',-609.,717.,85.,5.,3.4,None),b('lakehouse','east',24,-1,5.,13.,11.,.5)]
    for p in P:
        if p.z is None: q=p.points(1.); p.z=float(np.median(G(q[:,0],q[:,1])))
    return P
class Net:
    """railway, roads, tracks and paths, laid on the given ground"""
    def __init__(s,G):
        q=np.load(V+'rail.npz'); r=Line(np.c_[q['P'],q['z']-.80],2.9,x=q['x']); s.rail=r; x=r.x; r.on=~(((x>OLD[0])&(x<OLD[1])))
        for a,b in TUNNEL+BRIDGE: r.on&=~((x>=a)&(x<=b))
        s.fit(r,s.beside(r,G)); B=np.load(V+'stream.npy'); s.B=B; s.kb=cKDTree(B[:,:2]); s.R=side(G); s.kr=cKDTree(s.R[:,:2]); s.tb,s.tr=tangents(s.B),tangents(s.R); s.ways={}
        for nm in sorted(WAYS,key=lambda n:any(j is not None and j[0]=='mouth' for j in JOIN.get(n,()))):
            q=np.load(V+'way_%s.npz'%nm); k=str(q['kind']); l=Line(q['P'],dict(road=3.1 if nm in('east','west','corner') else 2.55 if nm=='quay' else 2.8,track=1.75,path=.7)[k]); l.kind=k; r_=1/np.maximum(np.abs(np.gradient(np.unwrap(np.arctan2(l.t[:,1],l.t[:,0])),l.s)),1e-6)
            if k!='path': l.hw=l.hw+soft(l.s,np.clip(17./r_-.35,0,1.3),14.)
            if nm=='corner': k_=ss(0,18,l.s); l.hw=2.1*(1-k_)+l.hw*k_                    # as wide as the village street where it begins
            s.join(nm,l)
            if k=='road': l.lane=l.hw-.55
            d,_=s.kb.query(l.P[:,:2]); dr,_=s.kr.query(l.P[:,:2]); g=G(l.P[:,0],l.P[:,1]); br=(d<4.6)|(dr<2.2)&(k!='path')
            if k!='path': br|=clean(l.P[:,2]-g>5.2,l.h,6,7)
            l.bridge=clean(br,l.h,5,1); l.start=START.get(nm,0.); l.on=~l.bridge&(l.s>=l.start); s.fit(l,s.beside(l,G)); s.ways[nm]=l
        s.ways={n:s.ways[n] for n in WAYS}; s.plots=plots(s,G); s.order=sorted(s.ways,key=lambda k:(dict(path=0,track=1,road=2)[s.ways[k].kind],k not in SIDE))
        L=[s.rail]+[l for l in s.ways.values() if l.kind!='path']; B=[s.beside(l,s.laid(G,l)) for l in L]                 # once more, now with everything else already in the ground: walls also stand where another road below has taken the hill away
        for l,b in zip(L,B): s.fit(l,b)
        g=s.laid(G)
        for l in s.ways.values():                                                             # a footpath lies on the ground, on a small bench, and is never steeper than stairs
            if l.kind=='path': z=soft(l.s,g(l.P[:,0],l.P[:,1]).astype(float),3.); l.P[:,2]=soft(l.s,envelope(l.s,z,.42),2.5); l.cut[:]=1.3; l.fill[:]=.9; l.wall[:]=False
    def laid(s,G,but=None):
        """the ground with railway, roads, tracks and level places in it, without the line 'but'"""
        def f(x,y):
            h=np.asarray(G(x,y),float)
            for p in s.plots: h=p.lay(h,x,y)[0]
            for n in s.order:
                if s.ways[n].kind!='path' and s.ways[n] is not but: h=s.cut(s.ways[n],h,x,y)[0]
            return h if s.rail is but else s.cut(s.rail,h,x,y)[0]
        return f
    def beside(s,l,G):
        """height of the ground at three distances from both rims"""
        n=l.right(); return [[G(l.P[:,0]+n[:,0]*sg*(l.hw+o),l.P[:,1]+n[:,1]*sg*(l.hw+o)) for o in(.6,6.6,8.6)] for sg in(1.,-1.)]
    def join(s,nm,l):
        """ends of a road where another one goes on, or where it opens into another one"""
        l.mouth=np.zeros(len(l.s)); l.dip=np.ones(len(l.s)); L=l.s[-1]; l.inside=[]
        for e,j in((l.s,JOIN.get(nm,(None,None))[0]),(L-l.s,JOIN.get(nm,(None,None))[1])):
            if j is None: l.dip*=ss(0,3.5,e)
            elif j[0]=='through': k=ss(0,12,e); l.hw=(3.1 if nm=='corner' else 2.85)*(1-k)+l.hw*k
            else:
                m=s.ways[j[1]]; i=int(np.argmin(e)); a=int(np.argmin(np.hypot(*(m.P[:,:2]-l.P[i,:2]).T))); g=np.gradient(m.P[:,2],m.s)[a]*m.t[a]; w=1-ss(3.5,13,e); l.cs=l.cs+w*(l.right()@g); l.P[:,2]=s.leave(l,m,e,l.P[:,2]*(1-w)+(m.P[a,2]+(l.P[:,:2]-m.P[a,:2])@g)*w); l.mouth=np.maximum(l.mouth,w); m.calm*=ss(9,14,np.abs(m.s-m.s[a])); l.calm*=ss(9,14,e); l.into=m; l.at=l.P[i,:2].copy(); b=int(np.argmin(np.abs(e-14))); sw=np.sign(m.near(l.P[b:b+1,0],l.P[b:b+1,1],60.)[2][0])
                k=np.flatnonzero(e<18); n_=l.right()[k]; tt=np.arange(0,8.01,.1)                       # rounded corners: both roads melt into each other
                for sd,sg in((0,1.),(1,-1.)):
                    o=l.hw[k][:,None]+tt[None]; X=l.P[k,0][:,None]+n_[:,0][:,None]*sg*o; Y=l.P[k,1][:,None]+n_[:,1][:,None]*sg*o; f=smin(m.rim(X.ravel(),Y.ravel()).reshape(X.shape),np.broadcast_to(tt[None],X.shape),6.5)<=0; f[:,0]=True; l.ext[sd,k]=np.maximum(l.ext[sd,k],tt[np.cumprod(f,1).sum(1)-1])
                l.inside.append((m,sw,float(l.s[i])))
    def leave(s,l,m,e,z,most=.19):
        """e: way from the mouth. A road that turns off at a sharp angle runs along on the main road for a while"""
        ok,_,r,zm=m.near(l.P[:,0],l.P[:,1],40.); o=np.argsort(e); on=ok[o]&(np.abs(r[o])<m.hw.min()+l.hw[o]+.5); k=int(np.argmin(on)) if not on.all() else len(on); e0=float(e[o[min(k,len(o)-1)]])
        if e0<9: return z
        z0=float(zm[o[k]]); q=np.where(e<=e0,zm,np.where(z>z0,np.minimum(z,z0+most*np.maximum(e-e0,0)),np.maximum(z,z0-most*np.maximum(e-e0,0)))); w=1-ss(70,90,e); return z*(1-w)+soft(l.s,q,2.5)*w
    def fit(s,l,B):
        """walls below and slopes above, from the ground beside the line"""
        z=l.P[:,2]
        for j in(0,1):
            a,b,c=B[j]; w=(z-a>.7)&(z-b>4.0); l.wall[j]=clean(w,l.h,8,5)&l.on; e=np.clip((c-z)/8.6,0,9.)
            near_=np.convolve(~l.on&(l.s>=getattr(l,'start',-1e9)),np.ones(int(9/l.h)|1),'same')>.5; l.cut[j]=soft(l.s,np.where((e>1.0)|(a-z<.3),3.4,1.15),9.); l.fill[j]=soft(l.s,np.where(l.wall[j]|near_|(z-a<.35)|(z-b>4.0),9.,.67),7.)           # steep where nothing or a wall is needed, a grassy bank elsewhere
    def cut(s,l,h,x,y,n=None,far=30.):
        """ground with this line laid in"""
        ok,u,r,z=l.near(x,y,far,True); q=u/l.h; j=np.clip(np.round(q).astype(int),0,len(l.s)-1); i=np.clip(q.astype(int),0,len(l.s)-2); t=np.clip(q-i,0,1); sd=(r<0).astype(int); v=lambda a:a[i]*(1-t)+a[i+1]*t; w=lambda a:a[sd,i]*(1-t)+a[sd,i+1]*t; hw,ext,cut,fill=v(l.hw),w(l.ext),w(l.cut),w(l.fill); path=getattr(l,'kind','')=='path'
        z=l.melt(x,y,z+v(l.cs)*np.clip(r,-hw-ext,hw+ext)); r=np.abs(r)-ext; a=np.maximum(r-hw,0); e=np.maximum(a-.35*(l.x is None),0); hi=z+e*cut*(1+(0 if n is None else n*.5))+(np.maximum(e-1.,0)*2.5 if path else np.maximum(e-6.,0)*1.6); e=np.maximum(a-.3*ss(1.,2.5,fill),0); lo=z-e*fill-(np.maximum(e-.8,0)*3. if path else 0); k=(.35 if path else .7)*ss(0,1.6,a)+1e-6; g=np.where(h>hi-k,smin(h,hi,k),h); g=np.where((g<lo+k)&(lo>-1e5),smax(g,lo,k),g); g=np.where(a<=0,z,g); return np.where(ok,g,h),np.where(ok,r,99.),j,np.where(ok&(a<=0),z,np.nan)
def cover():
    """where forest and where meadow, on an 8 m grid; steepness of the ground"""
    G=base2(); q=G.a; st=8.; a=cv2.resize(cv2.GaussianBlur(q,(0,0),3),(q.shape[1]//4,q.shape[0]//4),interpolation=cv2.INTER_AREA); g=cv2.GaussianBlur(a,(0,0),1.6); s=np.hypot(np.gradient(g,axis=0),np.gradient(g,axis=1))/st; X,Y=Grid(a,G.x0,G.y0,st).xy(); n=fbm(X,Y,scale=230,oct=4,seed=641); n2=fbm(X,Y,scale=70,oct=3,seed=642)
    far=lambda P:cKDTree(np.asarray(P)[:,:2]).query(np.stack([X.ravel(),Y.ravel()],-1))[0].reshape(X.shape)
    m=ss(.40,.24,s+n2*.10)*ss(-.10,.22,n)*.9; m*=ss(900,700,a)                                                            # clearings on gentle ground
    fan=ss(560,330,np.hypot((X+110),(Y-2600)*1.05)+n2*70)*ss(.55,.34,s); m=np.maximum(m,fan)                                # around the village
    m=np.maximum(m,ss(-50,10,inpoly(FARM,X,Y)+n2*30)); m=np.maximum(m,ss(260,150,np.hypot(X+540,(Y-2440)*1.4)+n2*60)*ss(.6,.4,s))      # farm, terrace above the village
    m=np.maximum(m,ss(420,240,np.hypot(X+930,Y-1230)+n*120)*ss(.5,.3,s)); m=np.maximum(m,ss(170,90,np.hypot(X-90,Y-2140)+n2*50)*ss(.6,.4,s))     # alp by the mountain lake, lookout above the lake
    alp=ss(1050,1450,a+n*260); d=np.clip(.90+n2*.9,.15,1)*(1-m)*(1-ss(1.25,1.9,s))*(1-alp)*(a>.8); np.savez(V+'cover.npz',mead=m.astype(np.float32),wood=d.astype(np.float32),slope=s.astype(np.float32),x0=G.x0,y0=G.y0,st=st); print('cover',m.shape,'meadow %.2f forest %.2f'%(m[a>.8].mean(),d[a>.8].mean()))
def reach():
    """points one can stand on or drive along: roads, paths and the open railway"""
    q=np.load(V+'rail.npz'); x=q['x']; o=np.ones(len(x),bool)
    for a,b in TUNNEL: o&=~((x>a+6)&(x<b-6))
    return np.concatenate([q['P'][o][::3]]+[np.load(V+'way_%s.npz'%n)['P'][::4,:2] for n in WAYS]+[p.points(6.) for p in Net(base2()).plots])
def beside_film(X,Y):
    """1 where carved rock may also stand inside the part that was kept from the film: away from its cliffs, bridge and tunnel mouths and from the ledge that leads behind the waterfall"""
    import glm,os; from scipy.spatial import cKDTree; K=W0+'b3d/game/pkg/'; P=[]
    for n in sorted(os.listdir(K)):
        if n.endswith('.glm') and n.startswith(('rock_face','rock_cut','rock_plug','portal_','stones_','edge_')): H,v,*_=glm.read(K+n); v=np.asarray(v,np.float64)+np.array(H.get('at') or [0,0,0]); P.append(v[(v[:,0]>-120)&(v[:,0]<260)&(v[:,1]>-260)&(v[:,1]<340)][:,:2])
    P=np.unique(np.round(np.concatenate(P)),axis=0); W_=np.concatenate([np.stack([np.linspace(a[0],b[0],24),np.linspace(a[1],b[1],24)],-1) for L in([(8,255),(38,186),(42.5,174),(46.5,162),(47.8,152),(49.3,142),(50.6,134),(52.2,127),(54.2,123.4),(56.2,122.3),(66,126)],) for a,b in zip(L,L[1:])])
    q=np.stack([X.ravel(),Y.ravel()],-1); return (ss(3.5,8.,cKDTree(P).query(q)[0])*ss(5.,10.,cKDTree(W_).query(q)[0])).reshape(X.shape)
def crags():
    """where the ground is steep enough for bare broken rock, and how large that rock is"""
    G=base2(); st=G.st; a=cv2.GaussianBlur(G.a,(0,0),1.2); s=np.hypot(np.gradient(a,axis=0),np.gradient(a,axis=1))/st; H,W=a.shape; X,Y=np.meshgrid(G.x0+(np.arange(W)+.5)*st,G.y0+(np.arange(H)+.5)*st); m=s>.55; c=np.zeros((H,W),np.float32); near_=np.zeros((H,W),np.float32)
    from scipy.spatial import cKDTree; q=np.load(V+'rail.npz'); k=(q['x']>-268)&(q['x']<-190); p=q['P'][k][:,:2]; i=(X>p[:,0].min()-60)&(X<p[:,0].max()+60)&(Y>p[:,1].min()-60)&(Y<p[:,1].max()+60); near_[i]=1-ss(28,52,cKDTree(p).query(np.c_[X[i],Y[i]])[0])          # the first thing that the player sees from the train: here rock begins on gentler slopes
    c[m]=ss(1.12,1.55,s[m]+.34*near_[m]+fbm(X[m],Y[m],scale=22,oct=4,seed=86)*.9)
    d=np.full((H,W),255,np.uint8); P=reach(); i=((P-[G.x0,G.y0])/st).astype(int); o=(i[:,0]>0)&(i[:,1]>0)&(i[:,0]<W)&(i[:,1]<H); d[i[o,1],i[o,0]]=0; d=cv2.distanceTransform(d,cv2.DIST_L2,5)*st; c*=ss(900,780,d)
    k=ss(-9,-2,inpoly(CORE,X,Y)); i=k>0; k[i]*=1-beside_film(X[i],Y[i]); o=(1-k)*(1-ss(-4,4,inpoly(FARM,X,Y))); v=(X>-330)&(X<110)&(Y>2500)&(Y<2990); o[v]*=1-ss(-30,-10,vin(X[v],Y[v])); c*=o
    b=np.clip(cv2.GaussianBlur((c>.4).astype(np.float32),(0,0),9/st)*1.25-.05,.10,1.); k=label(c>.3)[0]; n=np.bincount(k.ravel())*st*st; c*=np.where(n[k]<22,0,1)*(k>0); c=cv2.GaussianBlur(c,(0,0),.7); np.savez(V+'crags.npz',c=c.astype(np.float16),b=b.astype(np.float16),d=np.minimum(d,2000).astype(np.float16),o=o.astype(np.float16),x0=G.x0,y0=G.y0,st=st)
    for a_,b_ in((0,22),(22,70),(70,220),(220,900)): q=(d>=a_)&(d<b_)&(c>.3); print('rock %d to %d m from a road: %d m2 on the map, %d m2 of wall'%(a_,b_,q.sum()*st*st,(np.sqrt(1+s[q]**2)).sum()*st*st))
MOVED={(-18,2820):(-15.9,2816.2),(-52,2796):(-59.2,2788.8)}                             # two houses at the shore stood half on the street: place in the film, new place
def cutsq(a): (i,j),gx,gy,st,n=a; m=int(n*st); LAID[0].patch(gx+j*st+.5,gy+i*st+.5,m,m,1.); return (i,j),LAID[0].parts['cut'].reshape(n,m//n,n,m//n).max((1,3))
LAID=[None]
def cuts():
    """the rock that shows only because roads and railway were cut into the mountain (Ground.patch): the strongest value in every square of crags.npz, for settle.py rock"""
    import multiprocessing as mp; from scipy.spatial import cKDTree; q=np.load(V+'crags.npz'); gx,gy,st=(float(q[k]) for k in('x0','y0','st')); h,w=q['c'].shape; n=32; k=cKDTree(reach()); i,j=np.meshgrid(np.arange(0,h-n+1,n),np.arange(0,w-n+1,n),indexing='ij'); d=k.query(np.c_[gx+(j.ravel()+n/2)*st,gy+(i.ravel()+n/2)*st])[0]; T=[(a,b) for a,b,c in zip(i.ravel().tolist(),j.ravel().tolist(),d) if c<n*st*.71+27]; LAID[0]=Ground(); C=np.zeros((h,w),np.float32)
    with mp.get_context('fork').Pool(4) as p:
        for (a,b),c in p.imap_unordered(cutsq,[(t,gx,gy,st,n) for t in T],chunksize=8): C[a:a+n,b:b+n]=c
    np.savez_compressed(V+'cuts.npz',c=C.astype(np.float16),x0=gx,y0=gy,st=st); print('squares',len(T),'rock in cuts on',int((C>.3).sum()*st*st),'m2 of the map')
def village():
    """the ground of the village without the ripples it had in the film"""
    v=np.load(GEO+'vil.npz',allow_pickle=True)['v']; X,Y,z=v[...,0]+DX,v[...,1]+DY,v[...,2]; a,b=vraw_film(X,Y),vraw(X,Y)[0]; k=1-ss(.03,.15,np.abs(z-a)); n=z+np.clip(b-a,-.25,.25)*k; w=np.clip(cv2.GaussianBlur((np.abs(b-a)>.003).astype(np.float32),(0,0),4)*2,0,1)*cv2.GaussianBlur(k.astype(np.float32),(0,0),1.5)*k; g_=np.hypot(np.gradient(z,axis=0),np.gradient(z,axis=1))/.5; w=w*(1-ss(.0,.25,cv2.GaussianBlur((g_>.6).astype(np.float32),(0,0),2.5))); n=n*(1-w)+cv2.GaussianBlur(n.astype(np.float32),(0,0),2.2)*w;
    for h,(x_,y_) in MOVED.items():                                                       # level ground for the houses that moved
        q=next(p for p in np.load(GEO+'vil.npz',allow_pickle=True)['pads'] if abs(p[1]+DX-h[0])<.6 and abs(p[2]+DY-h[1])<.6); n=Plot('house',x_,y_,np.degrees(float(q[4])),6.2,6.1,float(q[3]),cut=.6,fill=.35).lay(n,X,Y)[0]
    np.save(V+'vil_z.npy',n.astype(np.float32)); print('village ground',n.shape,'changed by up to %.3f m, more than 1 cm on %d m2'%(np.abs(n-z).max(),(np.abs(n-z)>.01).sum()*.25))
def rough(X,Y,h,st,rk0=None):
    """small forms of the old near ground: ribs and hollows"""
    s=np.hypot(np.gradient(h,axis=1),np.gradient(h,axis=0))/st; rk=ss(.75,1.5,s); wx=fbm(X,Y,h,scale=17,oct=3,seed=81)*6; wy=fbm(X,Y,h,scale=17,oct=3,seed=82)*6; return (ridged(X+wx,Y+wy,h*.5,scale=13,oct=6,seed=83)-.4)*(1.0+4.2*rk)+fbm(X,Y,scale=5,oct=4,seed=84)*(.55+.5*rk)
def kerbs():
    """how far it is from every place of the village to the next stone that the quay builder has laid (place/st_quay.npz): kerbs, gutters, pebbles, setts, slabs"""
    import glm,re; Q=np.load(W0+'b3d/game/place/st_quay.npz'); P=[]
    for k in Q.files:
        if not re.search('quay_(kerb|gutter|pebble|sett|slab|rim|runnel|back|block)',k): continue
        v=np.asarray(glm.read(W0+'b3d/game/pkg/'+k.replace('__','/')+'.glm')[1],float); lo,hi=v.min(0),v.max(0); u=np.stack(np.meshgrid(np.linspace(lo[0],hi[0],max(int((hi[0]-lo[0])/.12),2)),np.linspace(lo[1],hi[1],3)),-1).reshape(-1,2); u=np.c_[u,np.zeros(len(u))]
        for m in Q[k]: P.append((u@m[:,:3].T+m[:,3])[:,:2])
    P=np.concatenate(P); st=.25; x0,y0=np.floor(P.min(0)-9); x1,y1=np.ceil(P.max(0)+9); X,Y=np.meshgrid(x0+st*(np.arange(int((x1-x0)/st))+.5),y0+st*(np.arange(int((y1-y0)/st))+.5)); d=cKDTree(P).query(np.c_[X.ravel(),Y.ravel()],distance_upper_bound=9.)[0].reshape(X.shape); np.savez_compressed(V+'kerbs.npz',d=np.minimum(d,9.).astype(np.float32),x0=x0,y0=y0,st=st); print('kerbs: points',len(P),'box',x0,y0,x1,y1)
class Ground:
    def __init__(s):
        s.base=Base(Fine()); s.net=Net(base2()); q=np.load(GEO+'near.npz'); v=q['v']; st=float(v[0,1,0]-v[0,0,0]); X,Y=v[...,0],v[...,1]; e=np.minimum.reduce([X-X[0,0],X[0,-1]-X,Y-Y[0,0],Y[-1,0]-Y]); z=v[...,2]+3.*(1-ss(0,14,e)); g=lambda a:Grid(a.astype(np.float32),X[0,0]-st/2,Y[0,0]-st/2,st); s.nh=Soft(cv2.GaussianBlur(z,(0,0),.9),X[0,0]-st/2,Y[0,0]-st/2,st); s.nm={k:g(q[k]) for k in('rock','gravel','mead','path','wet')}; s.hole=g(q['hole'])
        q=np.load(GEO+'vil.npz',allow_pickle=True); v=q['v']; st=.5; X,Y=v[...,0],v[...,1]; e=np.minimum.reduce([X-X[0,0],X[0,-1]-X,Y-Y[0,0],Y[-1,0]-Y]); z=np.load(V+'vil_z.npy').astype(float); z=z+3.*(1-ss(0,16,e))*(v[...,2]>0); g=lambda a:Grid(a.astype(np.float32),X[0,0]-st/2+DX,Y[0,0]-st/2+DY,st); s.vh=Soft(z,X[0,0]-st/2+DX,Y[0,0]-st/2+DY,st); s.vm={k:g(q[k]) for k in NAMES}; s.nogrow=g(q['nogrow']); c=np.array(VI.LANES['cam'][1],float)+[DX,DY]; d=cKDTree(resample(np.c_[c,c[:,0]*0],.5)[:,:2]).query(np.stack([X.ravel()+DX,Y.ravel()+DY],-1),distance_upper_bound=4.)[0].reshape(X.shape); w=1-ss(1.6,2.6,d); s.vm['mead']=g(np.maximum(q['mead'],q['path']*w)); s.vm['path']=g(q['path']*(1-w)); c=resample(np.c_[np.array(VI.LANES['main'][1],float),np.zeros(len(VI.LANES['main'][1]))],1.)[:81]+[DX,DY,0]; s.climb=Line(c,1.); q=np.array(VI.LANES['water'][1],float); c=resample(np.c_[q,np.zeros(len(q))],1.)+[DX,DY,0]; a=np.load(V+'way_corner.npz')['P'][0]; s.rest=Line(c[int(np.argmin(np.hypot(c[:,0]-a[0],c[:,1]-a[1])))+1:],1.)
        import os; s.creek=None; s.fill=None
        if os.path.exists(V+'fill.npz'): q=np.load(V+'fill.npz'); s.fill={k:f(q[k],float(q['x0']),float(q['y0']),float(q['st'])) for k,f in(('H',Soft),('K',Grid))}      # the two trenches beside the old cliff, closed (fill.py)
        s.kerb=None
        if os.path.exists(V+'kerbs.npz'): q=np.load(V+'kerbs.npz'); s.kerb=Grid(q['d'],float(q['x0']),float(q['y0']),float(q['st']))      # how far the next kerb or pavement of the village is (ground.py kerbs)
        s.bank=None
        if os.path.exists(V+'bank.npz'): q=np.load(V+'bank.npz'); s.bank={k:Grid(q[k],float(q['x0']),float(q['y0']),float(q['st'])) for k in 'HKG'}      # shores of the stream at the foot of the great bridge (fill.py bank)
        if os.path.exists(V+'creek_bed.npz'): q=np.load(V+'creek_bed.npz'); s.creek={k:Grid(q[k],float(q['x0'])-.25,float(q['y0'])-.25,.5) for k in 'HKTAL' if k in q}
        q=np.load(V+'lakes2.npz'); from scipy.ndimage import distance_transform_edt as _d; s.tarn=Grid((1-ss(24,34,_d(~(q['tarn']>0))*2.)).astype(np.float32),-3600.,-2600.,2.); s.lv=float(q['lv'])
        q=np.load(V+'cover.npz'); f=lambda k:Grid(q[k],float(q['x0']),float(q['y0']),float(q['st'])); s.mead,s.wood,s.slope=f('mead'),f('wood'),f('slope'); q=np.load(V+'crags.npz'); f=lambda k:Grid(q[k].astype(np.float32),float(q['x0']),float(q['y0']),float(q['st'])); s.rc,s.rb=f('c'),f('b'); s.ro=f('o') if 'o' in q else None; p=np.load(V+'rail.npz'); s.mouth=np.array([[np.interp(a,p['x'],p['P'][:,k]) for k in(0,1)] for ab in TUNNEL for a in ab if p['x'][0]<a<p['x'][-1]])
    def patch(s,x0,y0,nx,ny,st,pad=None):
        """heights and layers on a grid; corner points at x0+i*st, y0+j*st"""
        p=max(int(np.ceil(4./st)),4) if pad is None else pad; X,Y=np.meshgrid(x0+(np.arange(nx+2*p)-p)*st,y0+(np.arange(ny+2*p)-p)*st); x,y=X.ravel(),Y.ravel(); h=s.base(x,y); M={k:np.zeros(len(x)) for k in NAMES}; hole=np.zeros(len(x),bool)
        c=inpoly(CORE,x,y); f=inpoly(FARM,x,y); kc,kf=ss(0,12,c),ss(0,12,f); far=ss(-8,-26,y); kn=np.maximum(kc,kf)
        if ((c>-30)&(y<0)).any():                                                    # bridge place, south part: ribs without the old bank of the railway
            H=T.height(X,Y); H=H+rough(X,Y,H,st)*ss(5,14,s.net.kb.query(np.stack([x,y],-1))[0]).reshape(X.shape); h=h*(1-kc*far)+H.ravel()*kc*far; kn=np.maximum(kc*(1-far),kf)
        m=kn>0
        if m.any(): h[m]=h[m]*(1-kn[m])+s.nh(x[m],y[m])*kn[m]; hole[m]|=(s.hole(x[m],y[m],0)>.5)&(kn[m]>.5)
        if s.creek is not None:                                                      # the stream bed that the simulated water needs (torrent.py bed)
            K=s.creek['K'](x,y); m=K>0
            if m.any(): b,q,a=s.creek['H'](x[m],y[m]),s.creek['T'](x[m],y[m]),s.creek['A'](x[m],y[m]); a=a+np.minimum(a,1.5)*fbm(x[m],y[m],scale=5.,oct=4,seed=96)*.8; h[m]=h[m]*(1-K[m])+(b*(1-q)+np.maximum(b,smin(h[m],b+.2+.80*np.maximum(a,0),.5))*q)*K[m]       # banks of 40 degrees; where the mountain is steeper, rock stands behind them
        kf_=np.zeros(len(x)) if s.fill is None else s.fill['K'](x,y); m=kf_>0
        if m.any(): h[m]=h[m]*(1-kf_[m])+s.fill['H'](x[m],y[m])*kf_[m]
        gb_=np.zeros(len(x))
        if s.bank is not None and x.max()>-48 and x.min()<96 and y.max()>12 and y.min()<312: kb_=s.bank['K'](x,y); gb_=s.bank['G'](x,y); h=h*(1-kb_)+s.bank['H'](x,y)*kb_
        kv=ss(0,12,vin(x,y)) if (x.max()>-300)&(x.min()<100)&(y.max()>2540)&(y.min()<2960) else np.zeros(len(x)); m=kv>0
        if m.any(): h[m]=h[m]*(1-kv[m])+s.vh(x[m],y[m])*kv[m]
        wob=fbm(x,y,scale=3.,oct=4,seed=310); n1=fbm(x,y,scale=9.,oct=3,seed=651); N=s.net; free=1-np.maximum(kv,0)
        D={}; bed={}; order=N.order; FL={}
        for p_ in N.plots:                                                               # level places for buildings
            if x.max()<p_.x-60 or x.min()>p_.x+60 or y.max()<p_.y-60 or y.min()>p_.y+60: continue
            h,FL[p_.nm]=p_.lay(h,x,y,n1)
        for nm in order:
            l=N.ways[nm]; h,r,j,bed[nm]=N.cut(l,h,x,y,n1,9. if l.kind=='path' else 30.); D[nm]=(r,j)
        h,rr,jr,zb=N.cut(N.rail,h,x,y,n1); done=np.isfinite(zb)
        for nm in reversed(order): zb=bed[nm]; u=np.isfinite(zb)&~done; h[u]=zb[u]; done|=u            # no road takes away the bed of another one
        H=h.reshape(X.shape); hs=cv2.GaussianBlur(H.astype(np.float32),(0,0),max(1./st,.6)); sl=np.hypot(np.gradient(hs,axis=1),np.gradient(hs,axis=0)).ravel()/st; da,_=to_line(N.B,N.tb,N.kb,x,y,40.); db,_=to_line(N.R,N.tr,N.kr,x,y,40.); db=db+1.; dw=np.minimum(da,db)
        M['rock']=ss(.95,1.45,sl+fbm(x,y,scale=22,oct=4,seed=86)*.9); shore=(1-ss(.35,1.3,h+wob*.6+n1*.5)); M['gravel']=np.maximum.reduce([1-ss(3.2,6.2,dw+n1*4),shore,1-ss(2.7,3.3,rr+wob*.3)]); M['wet']=np.maximum(1-ss(2,9,dw),1-ss(.1,.55,h))
        t=s.tarn(x,y) if x.min()<-1000 and y.max()>500 and y.min()<1600 else np.zeros(len(x))
        if t.max()>0: ht=h-s.lv; M['gravel']=np.maximum(M['gravel'],t*(1-ss(.35,1.6,ht+wob*.6+n1*.5))); M['wet']=np.maximum(M['wet'],t*(1-ss(.1,.5,ht)))
        if s.creek is not None:
            K,q=s.creek['K'](x,y),s.creek['T'](x,y); fl=1-ss(.75,1.15,sl); gb=K*(1-q)*fl
            if 'L' in s.creek: lv=s.creek['L'](x,y,0); M['wet']=np.maximum(M['wet']*(1-K),(1-ss(.03,.40,h-lv+n1*.12+wob*.08))*(lv>-1e3)); gb=np.maximum(gb,(1-ss(.15,.75,h-lv+n1*.35+wob*.15))*(lv>-1e3)*fl)
            M['gravel']=np.maximum(M['gravel']*(1-K*(1-fl)),gb); M['rock']=M['rock']*(1-gb)
        M['mead']=np.clip(s.mead(x,y)+n1*.35*(4*s.mead(x,y)*(1-s.mead(x,y))),0,1); bare=M['rock'].copy()
        for k,G_,ks in((kn,s.nm,('rock','gravel','mead','path','wet')),(kv,s.vm,NAMES)):
            m=k>0
            if m.any():
                for q in NAMES: M[q][m]=M[q][m]*(1-k[m])+(G_[q](x[m],y[m])*(1 if q!='path' else 1-kf[m]) if q in G_ else 0.)*k[m]
        m=kf_>0
        if m.any():                                                                      # new hillside: rock where it is steep, grass on the rest
            new=dict(rock=bare[m],mead=np.clip(.8+n1[m]*.8,0,1)*(1-bare[m]),gravel=ss(.35,.8,wob[m]+.25)*bare[m]*(1-bare[m])*2)
            for q in NAMES: M[q][m]=M[q][m]*(1-kf_[m])+new.get(q,0.)*kf_[m]
        for q in('rock','mead','path'): M[q]=M[q]*(1-gb_)
        M['gravel']=np.maximum(M['gravel'],gb_)
        for nm in order:
            l=N.ways[nm]; r,j=D[nm]
            if l.kind=='path': M['path']=np.maximum(M['path'],1-ss(.55,1.0,r+wob*.45))
            elif l.kind=='track': M['path']=np.maximum(M['path'],np.maximum((1-ss(.24,.46,np.abs(r-.80)+wob*.16)),(1-ss(1.2,1.7,r+wob*.4))*.45)); M['mead']=np.maximum(M['mead'],(1-ss(1.3,2.6,r+wob*.6)))
            else: e=r-l.lane[j]; M['edge']=np.maximum(M['edge'],(1-ss(.35,1.0,e+wob*.7))*(1-M['lane'])); M['rock']=np.where(e<.4,0,M['rock']); M['path']=np.where(e<.3,0,M['path'])
        M['rock']=np.where(rr<3.2,0,M['rock'])
        for p_ in N.plots:
            if p_.nm not in FL: continue
            a=p_.signed(x,y)+wob*.35; k=1-ss(-.1,.35,a); near_=1-ss(2.,6.,a+n1*2)
            if p_.top!='mead':
                for q in NAMES: M[q]=np.where(q==p_.top,np.maximum(M[q],k),M[q]*(1-k))
                M['gravel']=np.maximum(M['gravel'],(1-ss(.3,1.3,a))*(1-k)*(1-M['lane']))
            M['mead']=np.maximum(M['mead'],near_*(1-k if p_.top!='mead' else 1)); M['rock']=np.where(a<.6,0,M['rock'])
        if (kv>0).any() and hasattr(s,'climb'):                                            # above the last house the village street becomes a footpath: far too steep for cars
            ok,u,r,_=s.climb.near(x,y,7.); k=np.where(ok,ss(s.climb.s[-1]+.4,s.climb.s[-1]-.4,u+wob*.3),0)*ss(.1,.8,np.min([D[nm][0]-N.ways[nm].hw[D[nm][1]] for nm in order if N.ways[nm].kind=='road'],0)); old=np.maximum(M['lane'],M['edge'])*k; M['lane']=M['lane']*(1-k); M['edge']=M['edge']*(1-k); M['quay']=M['quay']*(1-k); M['path']=np.maximum(M['path'],np.where(ok,1-ss(.65,1.15,np.abs(r)+wob*.4),0)*k); M['mead']=np.maximum(M['mead'],old)
        if (kv>0).any():                                                                 # the last metres of the lake street are meadow now: the street turns off in a bend
            ok,u,r,_=s.rest.near(x,y,5.); k=np.where(ok,ss(-.2,1.2,u+wob*.3)*(1-ss(3.2,4.2,np.abs(r))),0)*ss(.0,.6,D['corner'][0]-N.ways['corner'].hw[D['corner'][1]]); old=np.maximum(M['lane'],M['edge'])*k
            for q in('lane','edge','quay','path'): M[q]=M[q]*(1-k)
            M['mead']=np.maximum(M['mead'],old); k=(1-ss(7.5,8.5,np.hypot(x-51.5,y-2851)))*ss(.6,1.4,np.minimum(*[D[q][0]-N.ways[q].hw[D[q][1]] for q in('corner','east')])); M['path']=M['path']*(1-k); M['edge']=M['edge']*(1-k); M['mead']=np.maximum(M['mead'],k)      # a house stood here in the film, now the lake road does
        if s.kerb is not None and (kv>0).any():                                              # behind a kerb the meadow begins at once: only here and there a narrow bare strip is left
            k=s.kerb(x,y); k=np.where(k<8.,(1-ss(1.5,2.6,k+wob*.4))*(1-.75*(1-ss(.15,.55,k))*ss(.05,.45,n1+wob*.5)),0)*(1-M['lane'])*(1-ss(.2,.6,M['path'])); old=M['edge']*k; M['edge']=M['edge']-old; M['mead']=np.maximum(M['mead'],old)
        w=np.clip(s.wood(x,y),0,1)*(1-np.maximum(kn,np.maximum(kv,0)))*(1-ss(.05,.6,M['mead'])); M['mead']=np.where(M['mead']>w*.25,M['mead'],-w)                   # below nothing: how dense the wood is (dark floor under trees)
        A=np.maximum(rr-2.9,0); Zr=N.rail.P[jr,2]
        for p_ in N.plots:
            if p_.nm in FL: a_=FL[p_.nm]; c=a_<A; A=np.where(c,a_,A); Zr=np.where(c,p_.z,Zr)
        for nm in order:
            l=N.ways[nm]; r,j=D[nm]; a_=np.maximum(r-l.hw[j],0); c=a_<A; A=np.where(c,a_,A); Zr=np.where(c,l.P[j,2],Zr)
        E=s.rc(x,y); bw=None
        if s.creek is not None and st<=1. and (s.creek['K'](x,y)>0).any():               # new steep banks along the stream: broken rock there too
            K=s.creek['K'](x,y); hb=cv2.GaussianBlur(H.astype(np.float32),(0,0),max(.7/st,.6)); gr=np.hypot(np.gradient(hb,axis=1),np.gradient(hb,axis=0)).ravel()/st; r_=int(round(2.5/st)); k_=np.ones((2*r_+1,2*r_+1),np.uint8); rg=(cv2.dilate(hb,k_)-cv2.erode(hb,k_)).ravel(); E=np.maximum(E*(1-K*(1-s.creek['T'](x,y))*(1-ss(1.,1.5,gr))),ss(0,.25,K)*ss(1.02,1.5,gr+n1*.25)*ss(1.7,3.2,rg)); bw=np.clip(rg/15.,.1,.42)
        bf=None
        if (kf_>.02).any() and st<=2.:                                                       # the closed trenches: large broken blocks as in the old cliff
            hb=cv2.GaussianBlur(H.astype(np.float32),(0,0),max(.9/st,.6)); gr=np.hypot(np.gradient(hb,axis=1),np.gradient(hb,axis=0)).ravel()/st; r_=max(int(round(3./st)),1); k_=np.ones((2*r_+1,2*r_+1),np.uint8); rg=(cv2.dilate(hb,k_)-cv2.erode(hb,k_)).ravel(); E=np.maximum(E,ss(.15,.75,kf_)*ss(.92,1.32,gr+n1*.35)*ss(1.7,3.2,rg)); bf=np.clip(rg/9.,.15,1.)*(kf_>.02)
        bc=cu=cw=None
        if s.ro is not None and st<=1. and (A<24.).any():                                    # cuttings and steep slopes beside the ways were blasted out of the mountain: broken rock shows there too, and not only where the mountain itself was steep
            hb=cv2.GaussianBlur(H.astype(np.float32),(0,0),max(.7/st,.6)); gr=np.hypot(np.gradient(hb,axis=1),np.gradient(hb,axis=0)).ravel()/st; r_=max(int(round(2.5/st)),1); k_=np.ones((2*r_+1,2*r_+1),np.uint8); rg=(cv2.dilate(hb,k_)-cv2.erode(hb,k_)).ravel(); e_=ss(24,17,A)*ss(1.,1.38,gr+n1*.22)*ss(1.5,2.9,rg)*s.ro(x,y)*(1-kv); cu=np.where(e_>E+.05,e_,0.); E=np.maximum(E,e_); bc=np.clip(rg/10.,.12,.55)*(e_>.02); cw=ss(24,17,A)*ss(.95,1.35,gr+n1*.22)          # cw: steep right beside a way, whoever made it so
        if st<=1. and s.ro is not None and (E>.02).any():                                    # the foot of a wall: the rock goes down to the flat ground. Before, a last strip of the steep bank stayed meadow and stood in front of the rock as a row of green teeth
            r_=max(int(round(1./st)),1); k_=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r_+1,2*r_+1)); hf=H.astype(np.float32); up_=cv2.dilate(hf,k_).ravel()-h; dn=h-cv2.erode(hf,k_).ravel(); E=np.maximum(E,cv2.dilate(E.reshape(X.shape).astype(np.float32),k_).ravel()*ss(.45,1.1,up_)*ss(1.5,.6,dn))
        m=E>0; bg=np.full(len(x),.1); pull=np.zeros(X.shape+(3,))
        if m.any():
            bg[m]=s.rb(x[m],y[m]) if bw is None else np.maximum(s.rb(x[m],y[m]),bw[m]*(K[m]>0))
            if bf is not None: bg[m]=np.maximum(bg[m],bf[m])
            if bc is not None: bg[m]=np.maximum(bg[m],bc[m])
            mo=np.min(np.hypot(x[m][:,None]-s.mouth[:,0],y[m][:,None]-s.mouth[:,1]),1); k=ss(.25,2.6,A[m])
            if cw is not None: k=k+(ss(.05,.85,A[m])-k)*cw[m]          # a blasted wall stands with its foot beside the road, without a smooth strip
            k*=ss(5.5,11.,mo); E[m]*=k
            if cu is not None: cu[m]*=k; cw[m]*=E[m]
            q=cv2.GaussianBlur(H.astype(np.float32),(0,0),max(1.5/st,.6)); n=np.stack([-np.gradient(q,axis=1)/st,-np.gradient(q,axis=0)/st,np.ones(X.shape)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); pull=-n*(ss(.25,.7,E)*(.6+2.9*bg)).reshape(X.shape)[...,None]
        q=slice(p,p+ny),slice(p,p+nx); s.parts=dict(crag=E.reshape(X.shape)[q],cut=(np.zeros(X.shape) if cu is None else cu.reshape(X.shape))[q],blast=(np.zeros(X.shape) if cw is None else np.where(m,cw,0.).reshape(X.shape))[q],big=bg.reshape(X.shape)[q],pull=pull[q],edge=A.reshape(X.shape)[q],zroad=Zr.reshape(X.shape)[q],rail=rr.reshape(X.shape)[q],roads={k:v[0].reshape(X.shape)[q] for k,v in D.items()},stream=da.reshape(X.shape)[q]); return X[q],Y[q],H[q],np.stack([np.clip(M[k],-1 if k=='mead' else 0,1).reshape(X.shape)[q] for k in NAMES],-1).astype(np.float32),hole.reshape(X.shape)[q]
    def smooth(s,H,k): return cv2.GaussianBlur(H.astype(np.float32),(0,0),k).astype(float)
def picture(H,M,st):
    """seen from above, lit from the north west"""
    col=dict(lane=(120,120,125),quay=(165,160,150),rock=(150,146,140),gravel=(178,172,160),mead=(120,150,70),path=(170,150,115),edge=(140,125,95),wet=(80,90,80)); im=np.ones(H.shape+(3,))*np.array([62,84,48]); 
    for k in('mead','rock','gravel','path','edge','quay','lane'): a=M[...,NAMES.index(k)][...,None]; im=im*(1-a)+np.array(col[k])*a
    w=H<0; im[w]=im[w]*.35+np.array([40,130,140])*.65; gx,gy=np.gradient(H,axis=1)/st,np.gradient(H,axis=0)/st; n=np.stack([-gx,-gy,np.ones_like(H)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); return (im*(.30+1.05*np.clip((n*np.array([-.55,.45,.70])).sum(-1),0,1))[...,None]).clip(0,255).astype(np.uint8)[::-1]
if __name__=='__main__':
    if sys.argv[1]=='cover': cover()
    if sys.argv[1]=='crags': crags()
    if sys.argv[1]=='cuts': cuts()
    if sys.argv[1]=='village': village()
    if sys.argv[1]=='kerbs': kerbs()
    if sys.argv[1]=='lines':
        N=Net(base2()); G=base2()
        for nm,l in list(N.ways.items())+[('rail',N.rail)]: print('%-7s'%nm,'walls right %d m left %d m'%tuple(l.wall.sum(1)*l.h),'' if nm=='rail' else 'bridges '+str([(round(l.s[a]),round(l.s[b]),l.P[(a+b)//2].round(1).tolist()) for a,b in runs(l.bridge)]))
    if sys.argv[1]=='look':
        import PIL.Image as I; x0,y0,x1,y1,st=(float(a) for a in sys.argv[2:7]); t=time.time(); G=Ground(); t1=time.time(); X,Y,H,M,O=G.patch(x0,y0,int((x1-x0)/st),int((y1-y0)/st),st); im=picture(H,M,st); I.fromarray(im).save(sys.argv[7],quality=90); print(H.shape,'load',round(t1-t,1),'patch',round(time.time()-t1,1),'s',H.min().round(1),H.max().round(1),np.isnan(H).sum())
