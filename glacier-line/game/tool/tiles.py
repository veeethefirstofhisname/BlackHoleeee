"""the whole ground cut into tiles: small and fine beside roads and railway, large and coarse far away.
tiles.py plan | make [x0 y0 x1 y1 | water | cuts (everything beside roads and railway) | way NAME ...] | far"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); from model import *; import os,multiprocessing as mp
OUT=W0+'b3d/game/pkg/land/'; X0,Y0,NX,NY,ROOT=-3584.,-2560.,7,8,1024.; N=256; ERR={.5:.025,1.:.07,2.:.22,4.:.6}; DEEP={.5:.7,1.:1.6,2.:4.,4.:9.}; NEAR={2.:900.,1.:270.,.5:48.}
def lines():
    q=np.load(V+'rail.npz'); a=[q['P'][::2]]; [a.append(np.load(V+'way_%s.npz'%n)['P'][::3,:2]) for n in WAYS]; g=np.stack(np.meshgrid(np.arange(-290,70,14.),np.arange(2540,2900,14.)),-1).reshape(-1,2); g=g[vin(g[:,0],g[:,1])>-10]; f=np.stack(np.meshgrid(np.arange(-250,-130,14.),np.arange(380,600,14.)),-1).reshape(-1,2); f=f[inpoly(FARM,f[:,0],f[:,1])>0]; B=np.load(V+'stream.npy')[:,:2]; B=B[np.r_[0,np.cumsum(np.hypot(*np.diff(B,axis=0).T))]>1690][::6]; return cKDTree(np.concatenate(a+[g,f,B]+[p.points(5.) for p in Net(base2()).plots]))
def plan():
    """[(x,y,size)]: a square is split as long as a road is close enough"""
    k=lines(); T=[]
    def go(x,y,s):
        st=s/N; d=max(abs(0),k.query([x+s/2,y+s/2],p=np.inf)[0]-s/2)
        if st>.5 and d<NEAR[st/2]:
            for i in(0,1):
                for j in(0,1): go(x+i*s/2,y+j*s/2,s/2)
        else: T.append((x,y,s))
    for i in range(NX):
        for j in range(NY): go(X0+i*ROOT,Y0+j*ROOT,ROOT)
    return T
def watery(x,y,s):
    """does the square touch the new bed of the stream or the mountain lake?"""
    if 'k' not in WAT: q=np.load(V+'creek_bed.npz'); i,j=np.nonzero((q['K']>0)|(q['L']>-1e3)); l=np.load(V+'lakes2.npz'); a,b=np.nonzero(l['tarn']>0); WAT['k']=np.concatenate([np.stack([float(q['x0'])+j*.5,float(q['y0'])+i*.5],-1),np.stack([-3599.+b*2,-2599.+a*2],-1)])
    p=WAT['k']; return bool(((p[:,0]>x-36)&(p[:,0]<x+s+36)&(p[:,1]>y-36)&(p[:,1]<y+s+36)).any()) if x<-1000 and y>400 else bool(((p[:,0]>x-3)&(p[:,0]<x+s+3)&(p[:,1]>y-3)&(p[:,1]<y+s+3)).any())
WAT={}
def beside(ways,x,y,s,far=34.):
    """does one of these roads come close to the square?"""
    p=np.concatenate([np.load(V+'way_%s.npz'%n)['P'][:,:2] for n in ways]); return bool((np.hypot(np.maximum(np.abs(p[:,0]-x-s/2)-s/2,0),np.maximum(np.abs(p[:,1]-y-s/2)-s/2,0))<far).any())
def tile(q):
    x,y,s=q; t=time.time(); st=s/N; X,Y,H,M,O=G.patch(x-st,y-st,N+3,N+3,st); n=np.stack([-(H[1:-1,2:]-H[1:-1,:-2])/(2*st),-(H[2:,1:-1]-H[:-2,1:-1])/(2*st),np.ones((N+1,N+1))],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); c=slice(1,-1); X,Y,H,M,O,U=X[c,c],Y[c,c],H[c,c].copy(),M[c,c].copy(),O[c,c],G.parts['pull'][c,c].copy()
    for side,(xa,ya) in dict(w=(x-1,y+s/2),e=(x+s+1,y+s/2),s=(x+s/2,y-1),n=(x+s/2,y+s+1)).items():                        # beside a coarser tile: lie exactly on its edge
        b=next((p for p in PLAN if p[0]<=xa<p[0]+p[2] and p[1]<=ya<p[1]+p[2]),None)
        if b is None or b[2]<=s: continue
        S=b[2]/N; k=int(round(S/st)); m=N//k+1; v=side in 'we'; hx=x if side!='e' else x+s; hy=y if side!='n' else y+s; _,_,h,l,_=G.patch(hx,hy,1 if v else m,m if v else 1,S); h=h.ravel(); l=np.concatenate([l.reshape(-1,l.shape[-1]),G.parts['pull'].reshape(-1,3)],-1); u=np.arange(N+1)/k; h=np.interp(u,np.arange(m),h); l=np.stack([np.interp(u,np.arange(m),l[:,j]) for j in range(l.shape[1])],-1); w=(slice(None),0 if side=='w' else -1) if v else (0 if side=='s' else -1,slice(None)); H[w]=h; M[w]=l[:,:-3]; U[w]=l[:,-3:]
    keep=None if G.kerb is None or st>.5 else G.kerb(X.ravel(),Y.ravel()).reshape(X.shape)<.8; keep=keep if keep is not None and keep.any() else None      # below the stones of the village the ground stays as exact as it is
    at,v,n,L,f=mesh(X,Y,H,M,O,ERR[st],.12*(st/.5)**.8,nrm=n,pull=U,keep=keep); used=np.unique(f); r=np.full(len(v),-1); r[used]=np.arange(len(used)); f=r[f]; v,n,L=v[used],n[used],L[used]
    # a skirt all around, so that no light falls through the joints
    g=np.arange((N+1)**2).reshape(N+1,N+1); K=[]
    for e in(g[0],g[:,-1],g[-1,::-1],g[::-1,0]): e=r[e]; a,b=e[:-1],e[1:]; o=(a>=0)&(b>=0); K.append(np.stack([a[o],b[o]],-1))
    K=np.concatenate(K); w=np.unique(K); z=np.full(len(v),-1); z[w]=np.arange(len(w))+len(v); d=v[w].copy(); d[:,2]-=DEEP[st]; f=np.concatenate([f,np.stack([K[:,0],z[K[:,0]],K[:,1]],-1),np.stack([K[:,1],z[K[:,0]],z[K[:,1]]],-1)]); v,n,L=np.concatenate([v,d]),np.concatenate([n,n[w]]),np.concatenate([L,L[w]])
    nm='g%d_%d_%d'%(s,round(x),round(y)); b=save(nm,at,v,n,L,f,folder=OUT,step=.002 if st<=1 else .01); return nm,x,y,s,float(H.min()),float(H.max()),len(f),b,round(time.time()-t,1)
if __name__=='__main__':
    PLAN=plan(); os.makedirs(OUT,exist_ok=True)
    if sys.argv[1]=='plan': print({s:sum(1 for p in PLAN if p[2]==s) for s in(1024.,512.,256.,128.)},len(PLAN))
    if sys.argv[1]=='make':
        wa=sys.argv[2:3]==['water']; wy=sys.argv[3:] if sys.argv[2:3]==['way'] else []; cu=sys.argv[2:3]==['cuts']; rp=reach() if cu else None; w=[] if wa or wy or cu else [float(a) for a in sys.argv[2:6]]; w=w or [-1e9,-1e9,1e9,1e9]; todo=[p for p in PLAN if p[0]<w[2] and p[0]+p[2]>w[0] and p[1]<w[3] and p[1]+p[2]>w[1] and (not wa or watery(*p))]; todo=[p for p in todo if not wy or beside(wy,*p)]; todo=[p for p in todo if not cu or ((rp[:,0]>p[0]-34)&(rp[:,0]<p[0]+p[2]+34)&(rp[:,1]>p[1]-34)&(rp[:,1]<p[1]+p[2]+34)).any()]; cv2.setNumThreads(1); G=Ground(); t=time.time(); R=[]
        with mp.get_context('fork').Pool(int(os.environ.get('N','4'))) as p:
            for r in p.imap_unordered(tile,sorted(todo,key=lambda q:q[2]),chunksize=2):
                R.append(r)
                if len(R)%60==0: print(len(R),'of',len(todo),'%.1f M triangles %.1f MB'%(sum(a[6] for a in R)/1e6,sum(a[7] for a in R)/1e6),round(time.time()-t),'s',flush=True)
        old=json.load(open(OUT+'index.json')) if os.path.exists(OUT+'index.json') else {}; ok={'g%d_%d_%d'%(s,round(x),round(y)) for x,y,s in PLAN}; old={k:v for k,v in old.items() if k in ok}; old.update({r[0]:r[1:] for r in R}); json.dump(old,open(OUT+'index.json','w')); [os.remove(OUT+f) for f in os.listdir(OUT) if f.endswith('.glm') and f[:-4] not in ok]; print('done',len(R),'tiles, all together',len(old),'of',len(PLAN),'%.1f M triangles %.1f MB'%(sum(a[5] for a in old.values())/1e6,sum(a[6] for a in old.values())/1e6),round(time.time()-t),'s')
