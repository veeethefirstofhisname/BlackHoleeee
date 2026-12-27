"""the finished ground: the bent scan with railway, roads and paths cut in, painted with eight layers.
ground.py cover | lines | look x0 y0 x1 y1 step out.jpg"""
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
        P=np.asarray(P,float); L=along(P)[-1]; from scipy.interpolate import CubicSpline; n=int(L/h)+1; S=np.linspace(0,L,n); s.h=S[1]; s.P=CubicSpline(along(P),P)(S); s.s=S; t=np.gradient(s.P[:,:2],axis=0); s.t=t/np.linalg.norm(t,axis=1,keepdims=True); s.k=cKDTree(s.P[:,:2]); s.hw=np.full(n,float(hw)); s.on=np.ones(n,bool); s.wall=np.zeros((2,n),bool); s.cut=np.full((2,n),1.15); s.fill=np.full((2,n),.67); s.x=None if x is None else np.interp(S,along(P),x)
    def near(s,x,y,far):
        d,i=s.k.query(np.stack([x,y],-1),distance_upper_bound=far); ok=np.isfinite(d); i=np.where(ok,i,0); qx,qy=x-s.P[i,0],y-s.P[i,1]; tx,ty=s.t[i].T; a=qx*tx+qy*ty; r=qx*ty-qy*tx; end=((i==0)&(a<0))|((i==len(s.s)-1)&(a>0)); u=s.s[i]+np.clip(a,-s.h,s.h); return ok,np.clip(u,0,s.s[-1]),np.where(end,np.copysign(np.where(ok,d,1e9),r),r),np.interp(u,s.s,s.P[:,2])
    def right(s): return np.stack([s.t[:,1],-s.t[:,0]],-1)
def runs(m,gap=1):
    i=np.nonzero(m)[0]; return [] if not len(i) else [(int(a[0]),int(a[-1])) for a in np.split(i,np.nonzero(np.diff(i)>gap)[0]+1)]
def clean(m,h,fill,drop):
    """closes short gaps and removes short pieces (metres)"""
    f,d=int(fill/h),int(drop/h); m=np.pad(m,f+d+2,mode='edge'); m=binary_closing(m,np.ones(f+1)); m=binary_opening(m,np.ones(d+1)); return m[f+d+2:-(f+d+2)]
# railway, x = metres downhill from the tunnel mouth at the bridge: tunnels, and where it stands on arches
TUNNEL=[(-1500,-1252),(-1037,-954),(-568,-445),(0,836),(931,1072),(1149,1511),(1541,1571),(1726,1808),(2788,3522),(3653,3691),(4548,5000)]
BRIDGE=[(-1184,-1132),(-845,-745),(-627,-587),(-317,-261),(-136,0),(1095,1126),(2230,2262),(2333,2372),(3540,3631),(3960,4081),(4190,4437)]
OLD=(-196,3)                                                                   # built stone by stone already
class Net:
    """railway, roads, tracks and paths, laid on the given ground"""
    def __init__(s,G):
        q=np.load(V+'rail.npz'); r=Line(np.c_[q['P'],q['z']-.80],2.9,x=q['x']); s.rail=r; x=r.x; r.on=~(((x>OLD[0])&(x<OLD[1])))
        for a,b in TUNNEL+BRIDGE: r.on&=~((x>=a)&(x<=b))
        s.fit(r,G); B=np.load(V+'stream.npy'); s.B=B; s.kb=cKDTree(B[:,:2]); s.R=side(G); s.kr=cKDTree(s.R[:,:2]); s.tb,s.tr=tangents(s.B),tangents(s.R); s.ways={}
        for nm in WAYS:
            q=np.load(V+'way_%s.npz'%nm); k=str(q['kind']); l=Line(q['P'],dict(road=3.1 if nm in('east','west') else 2.8,track=1.75,path=.7)[k]); l.kind=k; r_=1/np.maximum(np.abs(np.gradient(np.unwrap(np.arctan2(l.t[:,1],l.t[:,0])),l.s)),1e-6)
            if k!='path': l.hw=l.hw+soft(l.s,np.clip(17./r_-.35,0,1.3),14.)
            if k=='road': l.lane=l.hw-.55
            d,_=s.kb.query(l.P[:,:2]); dr,_=s.kr.query(l.P[:,:2]); g=G(l.P[:,0],l.P[:,1]); br=(d<4.6)|(dr<2.2)
            if k!='path': br|=clean(l.P[:,2]-g>5.2,l.h,6,7)
            l.bridge=clean(br,l.h,5,1); l.on=~l.bridge; s.fit(l,G,k=='path'); s.ways[nm]=l
    def fit(s,l,G,path=False):
        """walls below and slopes above, from the ground beside the line"""
        n=l.right(); z=l.P[:,2]
        for j,sg in((0,1.),(1,-1.)):
            f=lambda o:G(l.P[:,0]+n[:,0]*sg*(l.hw+o),l.P[:,1]+n[:,1]*sg*(l.hw+o)); a,b,c=f(.6),f(6.6),f(8.6); w=(z-a>(.7 if not path else 1.4))&(z-b>4.0); l.wall[j]=clean(w,l.h,8,5)&l.on; e=np.clip((c-z)/8.6,0,9.)
            near_=np.convolve(~l.on,np.ones(int(9/l.h)|1),'same')>.5; l.cut[j]=soft(l.s,np.where((e>1.0)|(a-z<.3),3.4,1.15),9.); l.fill[j]=soft(l.s,np.where(l.wall[j]|near_|(z-a<.35)|(z-b>4.0),9.,.67),7.)           # steep where nothing or a wall is needed, a grassy bank elsewhere
    def cut(s,l,h,x,y,n=None,far=30.):
        """ground with this line laid in"""
        ok,u,r,z=l.near(x,y,far); j=np.clip(np.round(u/l.h).astype(int),0,len(l.s)-1); ok&=l.on[j]; sd=(r<0).astype(int); a=np.maximum(np.abs(r)-l.hw[j],0); hi=z+a*l.cut[sd,j]*(1+(0 if n is None else n*.5)); lo=z-np.maximum(a-.3*(l.fill[sd,j]>2),0)*l.fill[sd,j]; k=.7*ss(0,1.6,a)+1e-6; g=np.where(h>hi-k,smin(h,hi,k),h); g=np.where((g<lo+k)&(lo>-1e5),smax(g,lo,k),g); g=np.where(a<=0,z,g); return np.where(ok,g,h),np.where(ok,np.abs(r),99.),j
def cover():
    """where forest and where meadow, on an 8 m grid; steepness of the ground"""
    G=base2(); q=G.a; st=8.; a=cv2.resize(cv2.GaussianBlur(q,(0,0),3),(q.shape[1]//4,q.shape[0]//4),interpolation=cv2.INTER_AREA); g=cv2.GaussianBlur(a,(0,0),1.6); s=np.hypot(np.gradient(g,axis=0),np.gradient(g,axis=1))/st; X,Y=Grid(a,G.x0,G.y0,st).xy(); n=fbm(X,Y,scale=230,oct=4,seed=641); n2=fbm(X,Y,scale=70,oct=3,seed=642)
    far=lambda P:cKDTree(np.asarray(P)[:,:2]).query(np.stack([X.ravel(),Y.ravel()],-1))[0].reshape(X.shape)
    m=ss(.40,.24,s+n2*.10)*ss(-.10,.22,n)*.9; m*=ss(900,700,a)                                                            # clearings on gentle ground
    fan=ss(560,330,np.hypot((X+110),(Y-2600)*1.05)+n2*70)*ss(.55,.34,s); m=np.maximum(m,fan)                                # around the village
    m=np.maximum(m,ss(-50,10,inpoly(FARM,X,Y)+n2*30)); m=np.maximum(m,ss(260,150,np.hypot(X+540,(Y-2440)*1.4)+n2*60)*ss(.6,.4,s))      # farm, terrace above the village
    m=np.maximum(m,ss(420,240,np.hypot(X+930,Y-1230)+n*120)*ss(.5,.3,s)); m=np.maximum(m,ss(170,90,np.hypot(X-90,Y-2140)+n2*50)*ss(.6,.4,s))     # alp by the mountain lake, lookout above the lake
    alp=ss(1050,1450,a+n*260); d=np.clip(.90+n2*.9,.15,1)*(1-m)*(1-ss(1.25,1.9,s))*(1-alp)*(a>.8); np.savez(V+'cover.npz',mead=m.astype(np.float32),wood=d.astype(np.float32),slope=s.astype(np.float32),x0=G.x0,y0=G.y0,st=st); print('cover',m.shape,'meadow %.2f forest %.2f'%(m[a>.8].mean(),d[a>.8].mean()))
def rough(X,Y,h,st,rk0=None):
    """small forms of the old near ground: ribs and hollows"""
    s=np.hypot(np.gradient(h,axis=1),np.gradient(h,axis=0))/st; rk=ss(.75,1.5,s); wx=fbm(X,Y,h,scale=17,oct=3,seed=81)*6; wy=fbm(X,Y,h,scale=17,oct=3,seed=82)*6; return (ridged(X+wx,Y+wy,h*.5,scale=13,oct=6,seed=83)-.4)*(1.0+4.2*rk)+fbm(X,Y,scale=5,oct=4,seed=84)*(.55+.5*rk)
class Ground:
    def __init__(s):
        s.base=Base(Fine()); s.net=Net(base2()); q=np.load(GEO+'near.npz'); v=q['v']; st=float(v[0,1,0]-v[0,0,0]); X,Y=v[...,0],v[...,1]; e=np.minimum.reduce([X-X[0,0],X[0,-1]-X,Y-Y[0,0],Y[-1,0]-Y]); z=v[...,2]+3.*(1-ss(0,14,e)); g=lambda a:Grid(a.astype(np.float32),X[0,0]-st/2,Y[0,0]-st/2,st); s.nh=Soft(cv2.GaussianBlur(z,(0,0),.9),X[0,0]-st/2,Y[0,0]-st/2,st); s.nm={k:g(q[k]) for k in('rock','gravel','mead','path','wet')}; s.hole=g(q['hole'])
        q=np.load(GEO+'vil.npz',allow_pickle=True); v=q['v']; st=.5; X,Y=v[...,0],v[...,1]; e=np.minimum.reduce([X-X[0,0],X[0,-1]-X,Y-Y[0,0],Y[-1,0]-Y]); z=v[...,2]+3.*(1-ss(0,16,e))*(v[...,2]>0); g=lambda a:Grid(a.astype(np.float32),X[0,0]-st/2+DX,Y[0,0]-st/2+DY,st); s.vh=Soft(z,X[0,0]-st/2+DX,Y[0,0]-st/2+DY,st); s.vm={k:g(q[k]) for k in NAMES}; s.nogrow=g(q['nogrow'])
        q=np.load(V+'cover.npz'); f=lambda k:Grid(q[k],float(q['x0']),float(q['y0']),float(q['st'])); s.mead,s.wood,s.slope=f('mead'),f('wood'),f('slope')
    def patch(s,x0,y0,nx,ny,st,pad=None):
        """heights and layers on a grid; corner points at x0+i*st, y0+j*st"""
        p=int(np.ceil(4./st)) if pad is None else pad; X,Y=np.meshgrid(x0+(np.arange(nx+2*p)-p)*st,y0+(np.arange(ny+2*p)-p)*st); x,y=X.ravel(),Y.ravel(); h=s.base(x,y); M={k:np.zeros(len(x)) for k in NAMES}; hole=np.zeros(len(x),bool)
        c=inpoly(CORE,x,y); f=inpoly(FARM,x,y); kc,kf=ss(0,12,c),ss(0,12,f); far=ss(-8,-26,y); kn=np.maximum(kc,kf)
        if ((c>-30)&(y<0)).any():                                                    # bridge place, south part: ribs without the old bank of the railway
            H=T.height(X,Y); H=H+rough(X,Y,H,st)*ss(5,14,s.net.kb.query(np.stack([x,y],-1))[0]).reshape(X.shape); h=h*(1-kc*far)+H.ravel()*kc*far; kn=np.maximum(kc*(1-far),kf)
        m=kn>0
        if m.any(): h[m]=h[m]*(1-kn[m])+s.nh(x[m],y[m])*kn[m]; hole[m]|=(s.hole(x[m],y[m],0)>.5)&(kn[m]>.5)
        kv=ss(0,12,vin(x,y)) if (x.max()>-300)&(x.min()<100)&(y.max()>2540)&(y.min()<2960) else np.zeros(len(x)); m=kv>0
        if m.any(): h[m]=h[m]*(1-kv[m])+s.vh(x[m],y[m])*kv[m]
        wob=fbm(x,y,scale=3.,oct=4,seed=310); n1=fbm(x,y,scale=9.,oct=3,seed=651); N=s.net; free=1-np.maximum(kv,0)
        D={}; order=sorted(N.ways,key=lambda k:dict(path=0,track=1,road=2)[N.ways[k].kind])
        for nm in order:
            l=N.ways[nm]
            if l.kind=='path':
                ok,u,r,z=l.near(x,y,12.); r=np.abs(r); w=1-ss(.75,2.2,r); hs=s.smooth(h.reshape(X.shape),1.6/st).ravel(); h=np.where(ok,h*(1-w)+hs*w,h); D[nm]=(np.where(ok,r,99.),None); continue
            h,r,j=N.cut(l,h,x,y,n1); D[nm]=(r,j)
        h,rr,jr=N.cut(N.rail,h,x,y,n1); H=h.reshape(X.shape); hs=cv2.GaussianBlur(H.astype(np.float32),(0,0),max(1./st,.6)); sl=np.hypot(np.gradient(hs,axis=1),np.gradient(hs,axis=0)).ravel()/st; da,_=to_line(N.B,N.tb,N.kb,x,y,40.); db,_=to_line(N.R,N.tr,N.kr,x,y,40.); db=db+1.; dw=np.minimum(da,db)
        M['rock']=ss(.95,1.45,sl+fbm(x,y,scale=22,oct=4,seed=86)*.9); shore=(1-ss(.35,1.3,h+wob*.6+n1*.5)); M['gravel']=np.maximum.reduce([1-ss(3.2,6.2,dw+n1*4),shore,1-ss(2.7,3.3,rr+wob*.3)]); M['wet']=np.maximum(1-ss(2,9,dw),1-ss(.1,.55,h)); M['mead']=np.clip(s.mead(x,y)+n1*.35*(4*s.mead(x,y)*(1-s.mead(x,y))),0,1)
        for k,G_,ks in((kn,s.nm,('rock','gravel','mead','path','wet')),(kv,s.vm,NAMES)):
            m=k>0
            if m.any():
                for q in NAMES: M[q][m]=M[q][m]*(1-k[m])+(G_[q](x[m],y[m])*(1 if q!='path' else 1-kf[m]) if q in G_ else 0.)*k[m]
        for nm in order:
            l=N.ways[nm]; r,j=D[nm]
            if l.kind=='path': M['path']=np.maximum(M['path'],1-ss(.55,1.0,r+wob*.45))
            elif l.kind=='track': M['path']=np.maximum(M['path'],np.maximum((1-ss(.24,.46,np.abs(r-.80)+wob*.16)),(1-ss(1.2,1.7,r+wob*.4))*.45)); M['mead']=np.maximum(M['mead'],(1-ss(1.3,2.6,r+wob*.6)))
            else: e=r-l.lane[j]; M['edge']=np.maximum(M['edge'],(1-ss(.35,1.0,e+wob*.7))*(1-M['lane'])); M['rock']=np.where(e<.4,0,M['rock']); M['path']=np.where(e<.3,0,M['path'])
        M['rock']=np.where(rr<3.2,0,M['rock'])
        q=slice(p,p+ny),slice(p,p+nx); s.parts=dict(rail=rr.reshape(X.shape)[q],roads={k:v[0].reshape(X.shape)[q] for k,v in D.items()},stream=da.reshape(X.shape)[q]); return X[q],Y[q],H[q],np.stack([np.clip(M[k],0,1).reshape(X.shape)[q] for k in NAMES],-1).astype(np.float32),hole.reshape(X.shape)[q]
    def smooth(s,H,k): return cv2.GaussianBlur(H.astype(np.float32),(0,0),k).astype(float)
def picture(H,M,st):
    """seen from above, lit from the north west"""
    col=dict(lane=(120,120,125),quay=(165,160,150),rock=(150,146,140),gravel=(178,172,160),mead=(120,150,70),path=(170,150,115),edge=(140,125,95),wet=(80,90,80)); im=np.ones(H.shape+(3,))*np.array([62,84,48]); 
    for k in('mead','rock','gravel','path','edge','quay','lane'): a=M[...,NAMES.index(k)][...,None]; im=im*(1-a)+np.array(col[k])*a
    w=H<0; im[w]=im[w]*.35+np.array([40,130,140])*.65; gx,gy=np.gradient(H,axis=1)/st,np.gradient(H,axis=0)/st; n=np.stack([-gx,-gy,np.ones_like(H)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); return (im*(.30+1.05*np.clip((n*np.array([-.55,.45,.70])).sum(-1),0,1))[...,None]).clip(0,255).astype(np.uint8)[::-1]
if __name__=='__main__':
    if sys.argv[1]=='cover': cover()
    if sys.argv[1]=='lines':
        N=Net(base2()); G=base2()
        for nm,l in list(N.ways.items())+[('rail',N.rail)]: print('%-7s'%nm,'walls right %d m left %d m'%tuple(l.wall.sum(1)*l.h),'' if nm=='rail' else 'bridges '+str([(round(l.s[a]),round(l.s[b]),l.P[(a+b)//2].round(1).tolist()) for a,b in runs(l.bridge)]))
    if sys.argv[1]=='look':
        import PIL.Image as I; x0,y0,x1,y1,st=(float(a) for a in sys.argv[2:7]); t=time.time(); G=Ground(); t1=time.time(); X,Y,H,M,O=G.patch(x0,y0,int((x1-x0)/st),int((y1-y0)/st),st); im=picture(H,M,st); I.fromarray(im).save(sys.argv[7],quality=90); print(H.shape,'load',round(t1-t,1),'patch',round(time.time()-t1,1),'s',H.min().round(1),H.max().round(1),np.isnan(H).sum())
