"""the ground of the game: a real laser scanned valley (USGS 3DEP, public), mirrored, with the bridge and the village fitted in.
land.py creek | bend        x to the right, y down the valley to the lake, z above the lake, metres"""
import sys; sys.dont_write_bytecode=True; W0='/tmp/claude-0/s/952884577171/scratchpad/'; sys.path[:0]=[W0+'dem',W0+'b3d/py']
import numpy as np,cv2,time,heapq; from numba import njit; from scipy.ndimage import map_coordinates,gaussian_filter,distance_transform_edt,label,binary_dilation
V=W0+'b3d/game/valley/'; DEM=W0+'dem/'; DX,DY=40.,500.                              # the village is moved by this much
import terrain as T, village as VI; from noise import fbm,ridged,ss,smin,smax; from layout import rail,rail_dist,resample,AXIS,FACE,PATH,BROOK,RZ
class Grid:
    """heights on a square grid; places are the middles of the cells"""
    def __init__(s,a,x0,y0,st): s.a,s.x0,s.y0,s.st=np.ascontiguousarray(a,np.float32),x0,y0,st
    def __call__(s,x,y,order=1): return map_coordinates(s.a,[(np.asarray(y)-s.y0)/s.st-.5,(np.asarray(x)-s.x0)/s.st-.5],order=order,mode='nearest',prefilter=False)
    def inside(s,x,y,m=2): h,w=s.a.shape; return (x>s.x0+m*s.st)&(x<s.x0+(w-m)*s.st)&(y>s.y0+m*s.st)&(y<s.y0+(h-m)*s.st)
    def xy(s): h,w=s.a.shape; return np.meshgrid(s.x0+(np.arange(w)+.5)*s.st,s.y0+(np.arange(h)+.5)*s.st)
def depth(d,x,y):
    """lake floor by distance from the shore"""
    q=.16*np.minimum(d,14)+.42*np.clip(d-14,0,160)+.12*np.maximum(d-174,0); return -np.minimum(q+fbm(x,y,scale=45,oct=4,seed=611)*np.clip(d*.10,0,7),210.)
def water(a,st,tarn=(333.,4e4)):
    """lake cells of the scan (perfectly level there): the big lake and the mountain lake with its level"""
    big=a<.06; f=np.zeros(a.shape,bool); f[1:-1,1:-1]=(np.abs(a[1:-1,1:-1]-a[1:-1,:-2])<.003)&(np.abs(a[1:-1,1:-1]-a[1:-1,2:])<.003)&(np.abs(a[1:-1,1:-1]-a[:-2,1:-1])<.003)&(np.abs(a[1:-1,1:-1]-a[2:,1:-1])<.003)&(a[1:-1,1:-1]>100); l,n=label(f); c=np.bincount(l.ravel()); c[0]=0; k=int(np.argmax(c)); t=l==k; lv=float(np.median(a[t])); t=binary_dilation(t,iterations=2)&(np.abs(a-lv)<.05); return big,t,lv
def floor(a,x0,y0,st):
    """scan with a lake floor instead of the flat water"""
    big,tarn,lv=water(a,st); g=Grid(a,x0,y0,st); X,Y=g.xy(); b=a.copy(); d=distance_transform_edt(big)*st; b[big]=depth(d[big],X[big],Y[big])
    if tarn.sum()*st*st>4e4: d=distance_transform_edt(tarn)*st; b[tarn]=lv+np.maximum(depth(d[tarn],X[tarn],Y[tarn])*.35,-32.)
    return b,big,tarn,lv
@njit(cache=True)
def flood(z,w):
    """from the water upwards (Barnes): for every cell the cell its water runs to, and the order"""
    h,l=z.shape; n=h*l; par=np.full(n,-1,np.int32); done=np.zeros(n,np.bool_); q=[(np.float32(0),np.int32(0))]; q.pop(); order=np.empty(n,np.int32); k=0; f=z.copy().ravel()
    for i in range(n):
        r,c=i//l,i%l
        if w[r,c] or r==0 or c==0 or r==h-1 or c==l-1: heapq.heappush(q,(f[i],np.int32(i))); done[i]=True
    while q:
        e,i=heapq.heappop(q); order[k]=i; k+=1; r,c=i//l,i%l
        for a in range(-1,2):
            for b in range(-1,2):
                rr,cc=r+a,c+b
                if (a or b) and 0<=rr<h and 0<=cc<l:
                    j=rr*l+cc
                    if not done[j]:
                        done[j]=True; par[j]=i
                        if f[j]<e: f[j]=e
                        heapq.heappush(q,(f[j],np.int32(j)))
    return par,order,f
@njit(cache=True)
def gather(par,order):
    a=np.ones(len(par),np.float32)
    for k in range(len(order)-1,-1,-1):
        i=order[k]; p=par[i]
        if p>=0: a[p]+=a[i]
    return a
def creek():
    """courses of the real streams: the main one from high up in the valley, and the side gorge from the west"""
    r=np.load(DEM+'r2.npy'); st=2; x0,y0=-3600,-2600; x1=x0+2400; z=r[:,1200:3200].copy(); big=z<.06; t=time.time(); par,order,f=flood(z.astype(np.float32),big); acc=gather(par,order).reshape(z.shape)*st*st; h,l=z.shape; w=np.where(big,0,acc)
    for nm,y,a,b in(('creek',-2300,1000,2800),('gorge',-900,-1100,-300)):
        r_=int((y-y0)/st); c0,c1=int((a-x1)/st),int((b-x1)/st); i=int(r_*l+c0+np.argmax(w[r_,c0:c1])); q=[]
        while i>=0 and not big.flat[i]: q.append((x1+(i%l+.5)*st,y0+(i//l+.5)*st,float(z.flat[i]))); i=int(par[i])
        q=np.array(q); s=along(q); np.save(V+nm+'.npy',q); print(nm,len(q),'length',int(s[-1]),'from',q[0],'to',q[-1],round(time.time()-t,1),'s')
        if nm=='gorge': print([(int(u),int(v),int(k)) for u,v,k in q[:int(np.argmin(np.hypot(q[:,0]-120,q[:,1]-110)))][::14]])

# ------------------------------------------------------------------ course and height of the stream in the game
def along(p): return np.r_[0,np.cumsum(np.hypot(np.diff(p[:,0]),np.diff(p[:,1])))]
def brook_line():
    """x, y, height: the real stream above and below, my own course through the gorge under the bridge"""
    c=np.load(V+'creek.npy'); s=along(c); k0=int(np.argmin(np.hypot(c[:,0]-359,c[:,1]+297))); k1=int(np.argmin(np.hypot(c[:,0]-25,c[:,1]-459)))
    b=T.bed(); m=(b[:,1]>-158)&(b[:,1]<300); up,dn=c[:k0+1],c[k1:]; g=np.array([(262,-236),(202,-196)],float); mid=b[m][::4]
    P=np.vstack([up[:,:2],g,mid[:,:2],[(8,352),(17,410)],dn[:,:2]]); s=along(P); i0=len(up)+len(g); i1=i0+len(mid)-1; z=np.interp(s,s[i0:i1+1],mid[:,2])
    ku=int(np.argmin(np.hypot(P[:i0,0]-1415,P[:i0,1]+1285))); zu=c[ku,2]; q=np.linspace(0,1,i0-ku); z[:ku+1]=c[:ku+1,2]; t=(s[ku:i0]-s[ku])/(s[i0]-s[ku]); z[ku:i0]=zu*(1-t)+mid[0,2]*t                        # flat floor behind the rock barrier
    j0=i1+3; nat=c[k1:,2]; e=s[j0:]-s[i1]; add=(mid[-1,2]-15-nat[0])*np.clip(1-(s[j0:]-s[j0])/820.,0,1)**1.35; z[j0:]=nat+add; z[i1+1:j0]=np.interp(s[i1+1:j0],[s[i1],s[j0]],[mid[-1,2],z[j0]])
    n=int(s[-1]/2); S=np.linspace(0,s[-1],n); o=np.c_[np.interp(S,s,P[:,0]),np.interp(S,s,P[:,1]),np.interp(S,s,z)]; core=(S>s[i0])&(S<s[i1]); f=o.copy()
    for a in(0,1,2): f[:,a]=cv2.GaussianBlur(o[:,a:a+1],(1,0+31),6)[:,0]
    f[core]=o[core]; f[:,2]=np.minimum.accumulate(f[:,2]-1e-3*np.arange(n))+0; return f
RAVINE=np.array([(-259,-147,312),(-241,-119,307),(-221,-88,302),(-204,-50,298),(-190,0,294),(-176,52,290),(-161,102,286),(-146,150,278),(-122,200,262),(-92,248,245),(-56,292,227),(-26,330,213),(2,362,205)],float)          # side stream, led round the hill beside the bridge
CORE=np.array([(-54,-154),(-58,-90),(-60,0),(-60,60),(-58,104),(-42,150),(-37,200),(-35,250),(-30,302),(52,302),(96,268),(186,238),(204,150),(196,0),(188,-90),(166,-154)],np.float32)       # kept exactly: bridge, gorge, cliff
VILLAGE=np.array([(-318,2470),(-318,2124),(-296,2062),(-116,2060),(-96,2112),(-56,2150),(-16,2190),(26,2250),(30,2440)],np.float32)+[40,500]
def inpoly(P,x,y):
    """distance inside a polygon (negative outside)"""
    sh=np.shape(x); x,y=np.ravel(x).astype(float),np.ravel(y).astype(float); ins=np.zeros(len(x),bool); d=np.full(len(x),1e9); n=len(P)
    for i in range(n):
        ax,ay=P[i]; bx,by=P[(i+1)%n]; c=((ay>y)!=(by>y))&(x<(bx-ax)*(y-ay)/(by-ay+1e-12)+ax); ins^=c; t=np.clip(((x-ax)*(bx-ax)+(y-ay)*(by-ay))/((bx-ax)**2+(by-ay)**2),0,1); d=np.minimum(d,np.hypot(x-ax-t*(bx-ax),y-ay-t*(by-ay)))
    return np.where(ins,d,-d).reshape(sh)
def vraw(X,Y):
    """designed ground of the village (places of the game)"""
    X=np.asarray(X)-DX; Y=np.asarray(Y)-DY; d,s_=VI.shore(X,Y); L=VI.shore_line()[3]; Q=VI.QUAY; q=ss(L[Q[0]]-14,L[Q[0]],s_)*ss(L[Q[1]]+14,L[Q[1]],s_); dn=d+fbm(X,Y,scale=26,oct=4,seed=301)*5.*(1-q)
    z=np.where(dn>0,.02+.105*np.minimum(dn,9)+.050*np.maximum(dn-9,0)+.00030*np.maximum(dn-9,0)**2,-.16*np.minimum(-dn,14)-.42*np.maximum(-dn-14,0)); wall=1.28+.020*np.maximum(d,0)+.050*np.maximum(d-9,0)+.00030*np.maximum(d-9,0)**2; zq=np.where(d>0,wall,-1.1-.12*np.minimum(-d,12)-.42*np.maximum(-d-12,0)); z=z*(1-q)+zq*q
    return z+(fbm(X,Y,scale=60,oct=4,seed=302)*2.0+fbm(X,Y,scale=13,oct=3,seed=303)*.35)*ss(8,40,d)+9.5*ss(2126,2086,Y+.10*(X+205))*ss(-330,-290,X),d
def shore_exact(X,Y):
    """distance from the water's edge of the village (land positive) and metres along it, measured to the line itself and not to its points: no ripples"""
    a,t,T,L=VI.shore_line(); p=np.stack([np.ravel(X),np.ravel(Y)],-1).astype(float); _,i=T.query(p); best=np.full(len(p),1e18); D=np.zeros(len(p)); U=np.zeros(len(p))
    for o in(-1,0):
        j=np.clip(i+o,0,len(a)-2); e=a[j+1]-a[j]; w=p-a[j]; k=np.clip((w*e).sum(1)/np.maximum((e*e).sum(1),1e-9),0,1); q=w-e*k[:,None]; d=np.hypot(*q.T); m=d<best-1e-9; c=e[:,0]*w[:,1]-e[:,1]*w[:,0]; D[m]=np.where(c[m]<0,1.,-1.)*d[m]; U[m]=(j+k)[m]; best[m]=d[m]
    return D.reshape(np.shape(X)),U.reshape(np.shape(X))
shore_film=VI.shore; VI.shore=shore_exact
def vraw_film(X,Y):
    """the same ground as it was made for the film: with ripples of a few centimetres, because distances were measured to points one metre apart"""
    VI.shore=shore_film; z=vraw(X,Y)[0]; VI.shore=shore_exact; return z
def vin(X,Y):
    """how far inside the village area (metres)"""
    d,_=VI.shore(np.asarray(X)-DX,np.asarray(Y)-DY); return np.minimum(inpoly(VILLAGE,X,Y),d+46)
FARM=np.array([(-256,392),(-226,372),(-196,372),(-160,430),(-128,492),(-128,560),(-160,592),(-214,584),(-236,540),(-252,470)],np.float32)
def bend(st=8.,x0=-2000.,y0=-2200.,x1=2200.,y1=3800.):
    """what has to be added to the scan so that bridge, farm, village and stream fit: a plate under tension"""
    import scipy.sparse as sp; from scipy.sparse.linalg import splu; t0=time.time(); r=np.load(DEM+'r2.npy'); b,big,tarn,lv=floor(r,-3600,-2600,2.); np.save(V+'scan2.npy',b); np.savez_compressed(V+'lakes2.npz',big=big,tarn=tarn,lv=lv); S=Grid(cv2.GaussianBlur(b,(0,0),1.5),-3600,-2600,2.); print('floor',round(time.time()-t0,1),'tarn level',lv,flush=True)
    w,h=int((x1-x0)/st),int((y1-y0)/st); X,Y=np.meshgrid(x0+(np.arange(w)+.5)*st,y0+(np.arange(h)+.5)*st); s=S(X,Y); D=np.zeros((h,w)); F=np.zeros((h,w),bool); F[:3]=F[-3:]=True; F[:,:3]=F[:,-3:]=True
    c=inpoly(CORE,X,Y)>0; D[c]=(T.height(X[c],Y[c])-s[c]); F|=c
    c=inpoly(FARM,X,Y)>0; D[c]=(T.height(X[c],Y[c])-s[c]); F|=c
    c=vin(X,Y)>0; D[c]=vraw(X[c],Y[c])[0]-s[c]; F|=c
    c=((np.abs(Y-2478)<st*.8)&(X>-262)&(X<190))|((np.abs(X-196)<st*.8)&(Y>2478)&(Y<2660)); D[c]=0; F|=c                    # natural ground again behind the village and beside it
    B=brook_line(); np.save(V+'stream.npy',B); cr=np.load(V+'creek.npy'); from scipy.spatial import cKDTree; k=cKDTree(B[:,:2]); d,i=k.query(cr[:,:2]); D_=B[i,2]-cr[:,2]                       # along the real stream: my height minus its height
    q=np.vstack([cr[:,:2]]); a=((q[:,1]-y0)/st).astype(int); b_=((q[:,0]-x0)/st).astype(int); ok=(a>3)&(a<h-3)&(b_>3)&(b_<w-3); go=np.load(V+'gorge.npy'); go=go[:int(np.argmin(np.hypot(go[:,0]+241,go[:,1]+119)))+1]; ra=resample(RAVINE[1:],3.); q=np.vstack([q,go[:,:2],ra[:,:2]]); D_=np.r_[D_,np.linspace(0,4,len(go)),np.maximum(0,ra[:,2]+3-S(ra[:,0],ra[:,1]))]; a=((q[:,1]-y0)/st).astype(int); b_=((q[:,0]-x0)/st).astype(int); ok=(a>3)&(a<h-3)&(b_>3)&(b_<w-3); n=np.zeros((h,w)); v=np.zeros((h,w)); np.add.at(n,(a[ok],b_[ok]),1); np.add.at(v,(a[ok],b_[ok]),D_[ok]); m=(n>0)&~F; D[m]=v[m]/n[m]; F|=m
    idx=-np.ones((h,w),np.int64); free=~F; idx[free]=np.arange(free.sum()); N=int(free.sum()); print('unknown',N,flush=True); l2=(st/70.)**2                      # tension: beyond about 70 m it hangs like a skin
    st_=[(0,0,20+4*l2)]+[(a,b,-8-l2) for a,b in((1,0),(-1,0),(0,1),(0,-1))]+[(a,b,2) for a,b in((1,1),(1,-1),(-1,1),(-1,-1))]+[(a,b,1) for a,b in((2,0),(-2,0),(0,2),(0,-2))]; I,J=np.nonzero(free); rows,cols,vals=[],[],[]; rhs=np.zeros(N)
    for a,b,c in st_:
        ii,jj=I+a,J+b; g=idx[ii,jj]; o=g>=0; rows.append(np.nonzero(o)[0]); cols.append(g[o]); vals.append(np.full(o.sum(),float(c))); rhs[~o]-=c*D[ii[~o],jj[~o]]
    A=sp.csc_matrix((np.concatenate(vals),(np.concatenate(rows),np.concatenate(cols))),shape=(N,N)); u=splu(A,permc_spec='MMD_AT_PLUS_A',options=dict(SymmetricMode=True)).solve(rhs); D[free]=u; np.savez(V+'bend.npz',D=D.astype(np.float32),x0=x0,y0=y0,st=st); print('bend',D.min().round(1),D.max().round(1),round(time.time()-t0,1),'s')
def to_line(P,t,k,x,y,far=np.inf):
    """distance to a line of points (exact, also between the points), and the place on it as a broken number"""
    x,y=np.ravel(x),np.ravel(y); d,i=k.query(np.stack([x,y],-1),distance_upper_bound=far); ok=np.isfinite(d); i=np.where(ok,i,0); n=len(P)-1; best=np.where(ok,d,99.); u=i.astype(float)
    for o in(-1,0):
        a=np.clip(i+o,0,n-1); ax,ay=P[a,0],P[a,1]; vx,vy=P[a+1,0]-ax,P[a+1,1]-ay; f=np.clip(((x-ax)*vx+(y-ay)*vy)/(vx*vx+vy*vy),0,1); e=np.hypot(x-ax-f*vx,y-ay-f*vy); m=ok&(e<best); best[m]=e[m]; u[m]=(a+f)[m]
    return best,u
def tangents(P): t=np.gradient(P[:,:2],axis=0); return t/np.linalg.norm(t,axis=1,keepdims=True)
MARSH=(-1340.,-980.,835.,1165.)                                               # flat end of the mountain lake: the scan is lower than the water there
def marsh_make():
    """smooth shore line at the flat end of the mountain lake (the scan has steps of 16 m there): signed distance, and the lake mask that belongs to it"""
    q=dict(np.load(V+'lakes2.npz')); t0=q.get('tarn0',q['tarn']).copy(); x0,x1,y0,y1=MARSH; i=slice(int((y0+2600)/2),int((y1+2600)/2)),slice(int((x0+3600)/2),int((x1+3600)/2)); pad=40; j=slice(i[0].start-pad,i[0].stop+pad),slice(i[1].start-pad,i[1].stop+pad); m=t0[j].astype(np.float32); n=fbm(*np.meshgrid(np.arange(m.shape[1])*2.,np.arange(m.shape[0])*2.),scale=38,oct=3,seed=661)
    f=gaussian_filter(m,8.)+n*.10; b=f>.5; l,_=label(b); c=np.bincount(l.ravel()); c[0]=0; b=l==c.argmax(); d=(distance_transform_edt(~b)-distance_transform_edt(b))*2.; d=gaussian_filter(d,1.2); c=(slice(pad,-pad),)*2; t=t0.copy(); t[i]=d[c]<0
    X,Y=np.meshgrid(-3599.+np.arange(1400)*2,-2599.+np.arange(1300,2200)*2); b=np.load(V+'bend.npz'); D=Grid(b['D'],float(b['x0']),float(b['y0']),float(b['st'])); S=np.load(V+'scan2.npy'); S[1300:2200,:1400]+=np.where(D.inside(X,Y),D(X,Y),0); lo=S<float(q['lv'])-.02; lo[i]=False; lo[:,1400:]=False; lo[:1300]=False; lo[2200:]=False; l,_=label(lo|t); k=np.bincount(l[t]).argmax(); e=(l==k)&~t; e&=distance_transform_edt(~t)*2.<60; t|=e; print('bays added',int(e.sum()),'cells')      # land beside the lake that lies lower than its water belongs to it
    q.update(tarn0=t0,tarn=t); np.savez_compressed(V+'lakes2.npz',**q); np.savez_compressed(V+'marsh.npz',d=d[c].astype(np.float32),x0=x0,y0=y0,lv=q['lv']); print('marsh',d[c].shape,'lake cells',int(t0[i].sum()),'->',int(t[i].sum()))
class Base:
    """ground without railway and roads"""
    def __init__(s,fine=None):
        q=np.load(V+'bend.npz'); s.D=Grid(q['D'],float(q['x0']),float(q['y0']),float(q['st'])); s.S=Grid(np.load(V+'scan2.npy'),-3600,-2600,2.); s.F=fine; s.B=np.load(V+'stream.npy'); from scipy.spatial import cKDTree; s.k=cKDTree(s.B[:,:2]); r=resample(RAVINE,2.); s.R=r; s.kr=cKDTree(r[:,:2]); s.tb,s.tr=tangents(s.B),tangents(r); q=np.load(V+'marsh.npz'); s.M=Grid(q['d'],float(q['x0']),float(q['y0']),2.); s.lv=float(q['lv'])
    def stream(s,x,y):
        """distance from the middle of the stream and its height there"""
        d,u=to_line(s.B,s.tb,s.k,x,y); return d.reshape(np.shape(x)),np.interp(u,np.arange(len(s.B)),s.B[:,2]).reshape(np.shape(x))
    def __call__(s,x,y):
        x=np.asarray(x,float); y=np.asarray(y,float); sh=x.shape; x=x.ravel(); y=y.ravel(); g=s.S if s.F is None else s.F; h=g(x,y).astype(float); m=s.D.inside(x,y); h[m]+=s.D(x[m],y[m],3)
        m=(x>-300)&(x<40)&(y>-170)&(y<400)                                                 # side stream
        if m.any():
            X,Y,H=x[m],y[m],h[m]; d,i=to_line(s.R,s.tr,s.kr,X,Y); f=np.interp(i,np.arange(len(s.R)),s.R[:,2]); w=fbm(X,Y,scale=18,oct=4,seed=621)*3.; W=fbm(X,Y,scale=62,oct=4,seed=625); q=np.maximum(d+w*.6-1.6+W*14*ss(6,30,d),0); t=q*(.80+.25*ss(-.3,.3,W)); led=fbm(X,Y,scale=34,oct=3,seed=626)*9; t=t+1.55*np.sin((t+led)*2*np.pi/12.5)*ss(3,12,q); c=f+t+(ridged(X+w*2,Y-w*2,scale=21,oct=5,seed=627)-.45)*5.*ss(4,18,d);          # rock steps and ribs, no even plane
            e=ss(0,22,i*2.)*ss(0,16,(len(s.R)-1-i)*2.); H=np.where(d<90,H*(1-e)+np.minimum(H,smin(H,c,2.5))*e,H); h[m]=H
        for P,f,w in((CORE,T.height,24.),(FARM,T.height,34.)):
            lo,hi=P.min(0)-w,P.max(0)+w; m=(x>lo[0])&(x<hi[0])&(y>lo[1])&(y<hi[1])
            if m.any(): X,Y=x[m],y[m]; k=ss(-w,0,inpoly(P,X,Y)); n=k>0; H=h[m]; H[n]=H[n]*(1-k[n])+f(X[n],Y[n])*k[n]; h[m]=H
        m=(x>-340)&(x<150)&(y>2500)&(y<3000)
        if m.any(): X,Y=x[m],y[m]; v=vin(X,Y); k=ss(-34,0,v+fbm(X,Y,scale=55,oct=4,seed=623)*34*ss(0,-12,v)); n=k>0; H=h[m]; H[n]=H[n]*(1-k[n])+vraw(X[n],Y[n])[0]*k[n]; h[m]=H
        m=(y>-2300)&(y<2440)&(x>-300)&(x<2200)                                              # bed of the stream
        if m.any():
            X,Y,H=x[m],y[m],h[m]; d,f=s.stream(X,Y); n=d<60; X,Y,Hn,d,f=X[n],Y[n],H[n],d[n],f[n]; i=ss(6,-6,inpoly(CORE,X,Y)); q=np.maximum(d-2.6+fbm(X,Y,scale=16,oct=3,seed=622)*1.6,0); L=f+.05+q*.42+q*q*.03; Hn=np.where(L<Hn,Hn*(1-i)+smin(Hn,L,1.)*i,Hn); Hn-=i*.75*(1-ss(1.,4.2,d)); H[n]=Hn; h[m]=H
        x0,x1,y0,y1=MARSH; m=(x>x0)&(x<x1)&(y>y0)&(y<y1)
        if m.any():                                                                          # wet meadow, a little higher than the lake
            X,Y,H=x[m],y[m],h[m]; d=s.M(X,Y); w=ss(0,26,np.minimum.reduce([X-x0,x1-X,Y-y0,y1-Y])); T_=s.lv+.09*np.clip(d,0,4)+.010*np.clip(d,0,90)+fbm(X,Y,scale=17,oct=4,seed=662)*.26*ss(1,14,d); e=np.maximum(-d,0); o=np.where(d>0,smax(H,T_,.5),smax(np.minimum(H,s.lv-.03-.05*e),s.lv-.06-.10*e-.006*e*e,.3)); h[m]=H+w*(o-H)
        return h.reshape(sh)
def basemap(st=2.,x0=-1400.,y0=-1500.,x1=2200.,y1=3200.):
    """the whole middle part as one height map, made in strips side by side"""
    import multiprocessing as mp; w,h=int((x1-x0)/st),int((y1-y0)/st); n=48; e=np.linspace(0,h,n+1).astype(int); t=time.time()
    with mp.get_context('fork').Pool(4,initializer=_ini) as p: r=p.map(_strip,[(x0,y0+a*st,w,b-a,st) for a,b in zip(e[:-1],e[1:])],chunksize=1)
    a=np.concatenate(r); np.savez(V+'base2.npz',a=a,x0=x0,y0=y0,st=st); print('base',a.shape,a.min(),a.max(),round(time.time()-t,1),'s'); return a
def _ini(): global _b; cv2.setNumThreads(1); _b=Base()
def _strip(q): x0,y0,w,h,st=q; X,Y=np.meshgrid(x0+(np.arange(w)+.5)*st,y0+(np.arange(h)+.5)*st); return _b(X,Y).astype(np.float32)
if __name__=='__main__' and sys.argv[1]=='creek': creek()
if __name__=='__main__' and sys.argv[1]=='bend': bend(); marsh_make()
if __name__=='__main__' and sys.argv[1]=='marsh': marsh_make()
if __name__=='__main__' and sys.argv[1]=='base': basemap(2.,-3600.,-2600.,3600.,5600.)
