"""real broken rock on every steep wall of the valley, as own models in front of the ground: fine beside the roads, coarser far away.
crag.py make [x0 y0 x1 y1 | water | cuts (everything beside roads and railway) | way NAME ...]"""
import sys; sys.dont_write_bytecode=True; import os; os.environ.setdefault('NUMBA_NUM_THREADS','1'); sys.path.insert(0,__file__.rsplit('/',1)[0]); from model import *; import multiprocessing as mp; from rock import facet,bedded; from noise import _fbm; from scipy.ndimage import map_coordinates as mc,spline_filter as sf
OUT=W0+'b3d/game/pkg/crag/'; S_=64.; CLASS=((20.,.16,.030,.5),(70.,.25,.065,.5),(220.,.5,.17,1.),(900.,1.,.42,2.))          # up to this distance: spacing, allowed error, grid of the ground it stands on
LEV=[((12.,12.,24.),2.5,.055,1.25,1),((4.8,4.8,9.0),1.05,.055,1.35,1),((2.0,2.0,2.7),.30,.06,1.25,0),((.85,.85,.80),.085,.08,1.2,0)]
def relief(P,big,st,s=0.,seed=41):
    """the same rock as the cliff beside the bridge: joint blocks of four sizes, layers, open cracks. Blocks smaller than the grid can show are left out"""
    q=bedded(P); h=np.zeros(len(P)); cr=np.zeros(len(P)); tone=np.zeros(len(P))
    for i,(c,a,w,t,b) in enumerate(LEV):
        m=min(c)
        if m<st*2.4: continue
        f,e,j=facet(q,c,seed+i*11,w,t); ck=np.exp(-(e*m/max(.055*m**.55,st*.45))**2); br=ss(-.15,.35,_fbm(q[:,0]/c[0]*.9,q[:,1]/c[1]*.9,q[:,2]/c[2]*.9,3,2.03,.5,seed+90+i,0)+.12); k=big if b else np.minimum(1,np.maximum(big*1.6,s*.95)); h+=k*(a*f-a*.55*ck*br); cr=np.maximum(cr,ck*br*[1.,.95,.8,.6][i]*min(1,.055*m**.55/(st*.45))); tone+=((j>>7)%1000/500.-1)*[.30,.35,.35,.25][i]
    b=q[:,2]; h+=_fbm(q[:,0]*.02,q[:,1]*.02,b*.42,4,2.1,.55,seed+7,0)*1.15*big; h+=_fbm(P[:,0]*1.1,P[:,1]*1.1,P[:,2]*1.1,5 if st<.3 else 3,2.1,.55,seed+8,1)*.075; return h,cr,tone
def cell(q):
    x0,y0,k=q; t=time.time(); _,st,err,gs=CLASS[k]; r=max(1,int(round(gs/st))); st=gs/r; m=int(np.ceil(6/gs)); n=int(round(S_/gs)); X,Y,H,_,_=G.patch(x0-m*gs,y0-m*gs,n+1+2*m,n+1+2*m,gs); p=G.parts; E,B,A=p['crag'],p['big'],p['edge']
    if E[m:-m,m:-m].max()<.3: return None
    # finer grid on the same ground
    N=n*r+1; i=m+np.arange(N)/r; I,J=np.meshgrid(i,i,indexing='ij'); u=lambda a,o=1:mc(sf(a.astype(float),3) if o==3 else a.astype(float),[I,J],order=o,prefilter=False); e=u(E); b=u(B); a=u(A); h0=u(H,3); hs=cv2.GaussianBlur(H.astype(np.float32),(0,0),max(1.5/gs,.6)); nx,ny=-u(np.gradient(hs,axis=1)/gs),-u(np.gradient(hs,axis=0)/gs); nn=np.stack([nx,ny,np.ones_like(nx)],-1); nn/=np.linalg.norm(nn,axis=-1,keepdims=True); XX,YY=np.meshgrid(x0+np.arange(N)*st,y0+np.arange(N)*st)
    on=e>.02; P=np.stack([XX[on],YY[on],h0[on]],1); w=ss(.05,.75,e[on]); bg=b[on]; s=ss(.05,.5,u(p['blast'])[on]); wall=np.maximum(.50+.50*ss(1.1,2.3,np.hypot(nx,ny)[on]),.95*s); o,cr,tone=relief(P,bg*wall,st,s); amp=np.maximum(np.minimum(1,.15+a[on]/9.),s*np.minimum(1,.4+a[on]/3.));          # s: blasted out of the mountain beside a way, rough down to its foot
    o=(o*amp+.85*bg)*w-(.45+1.15*bg)*(1-w); o=np.minimum(o,np.maximum(a[on]*.42-.12,-.4)); Z=np.zeros((N,N)); Z[on]=o; soft_=cv2.GaussianBlur(Z.astype(np.float32),(0,0),max(1.1/st,.8)); cav=np.clip((soft_[on]-o)/.55,-1,1)
    V=np.stack([XX,YY,h0],-1); V[on]+=nn[on]*o[:,None]; zr=u(p['zroad'],0)[on]; V[on,2]=np.where(a[on]<4,np.minimum(V[on,2],np.maximum(h0[on],zr-.25+.2*a[on])),V[on,2]); dz,iz=G.net.kb.query(P[:,:2]); wet=np.where(dz<14.,ss(3.2,.5,V[on][:,2]-G.net.B[iz,2]+dz*.15),0.)
    L=np.zeros((N,N,8),np.float32); L[on,4]=tone; L[on,5]=cr*np.minimum(1,.3+amp); L[on,6]=cav; L[on,7]=wet
    # triangles where rock is, with the direction taken from the finished surface
    c=slice(None); ex=np.zeros((N,N),bool); ex[on]=True; idx=np.arange(N*N).reshape(N,N); qa,qb,qc,qd=idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]; ok=ex[:-1,:-1]&ex[:-1,1:]&ex[1:,1:]&ex[1:,:-1]; d1=np.linalg.norm(V[:-1,:-1]-V[1:,1:],axis=-1)<=np.linalg.norm(V[:-1,1:]-V[1:,:-1],axis=-1); f=np.concatenate([np.stack([qa,qb,qc],-1)[d1&ok],np.stack([qa,qc,qd],-1)[d1&ok],np.stack([qa,qb,qd],-1)[~d1&ok],np.stack([qb,qc,qd],-1)[~d1&ok]]).astype(np.uint32)
    if len(f)<20: return None
    g1,g2=np.gradient(V,axis=1),np.gradient(V,axis=0); no=np.cross(g1,g2); no/=np.linalg.norm(no,axis=-1,keepdims=True)+1e-12; at=np.array([x0+S_/2,y0+S_/2,0.]); v=(V-at).reshape(-1,3).astype(np.float32); no=no.reshape(-1,3).astype(np.float32); L=L.reshape(-1,8); wv=np.full(8,.02,np.float32); wv[5]=.05; wv[6]=.04; out=np.empty(f.size,np.uint32); rr=np.zeros(1,np.float32); kk=mo.simplify_with_attributes(out,f.reshape(-1).copy(),v,L.copy(),wv*(err/.03)**.7,target_index_count=0,target_error=err,options=mo.SIMPLIFY_LOCK_BORDER|mo.SIMPLIFY_ERROR_ABSOLUTE,result_error=rr); f=out[:kk].reshape(-1,3); us=np.unique(f); rm=np.zeros(len(v),np.int64); rm[us]=np.arange(len(us)); f=rm[f]; v,no,L=v[us],no[us],L[us]
    nm='c%d_%d'%(round(x0),round(y0)); by=save(nm,at,v,no,L,f,mat='crag',lib='game',folder=OUT,step=.002 if k<2 else .005); return nm,x0,y0,S_,float(v[:,2].min()),float(v[:,2].max()),len(f),by,k,round(time.time()-t,1)
def beside(ways,x,y,s,far):
    """does one of these roads come close to the square?"""
    p=np.concatenate([np.load(V+'way_%s.npz'%n)['P'][:,:2] for n in ways]); return bool((np.hypot(np.maximum(np.abs(p[:,0]-x-s/2)-s/2,0),np.maximum(np.abs(p[:,1]-y-s/2)-s/2,0))<far).any())
if __name__=='__main__':
    q=np.load(V+'crags.npz'); c,d=q['c'].astype(np.float32),q['d'].astype(np.float32); os.makedirs(OUT,exist_ok=True); wa=sys.argv[2:3]==['water']; wy=sys.argv[3:] if sys.argv[2:3]==['way'] else []; cu=sys.argv[2:3]==['cuts']; rp=reach(); w=([] if wa or wy or cu else [float(a) for a in sys.argv[2:6]]) or [-1e9,-1e9,1e9,1e9]; todo=[]; B_=np.load(V+'creek_bed.npz'); bi,bj=np.nonzero(B_['K']>0); wp=np.stack([float(B_['x0'])+bj*.5,float(B_['y0'])+bi*.5],-1); gx,gy=float(q['x0']),float(q['y0']); fp=np.zeros((0,2))
    if os.path.exists(V+'fill.npz'): B_=np.load(V+'fill.npz'); bi,bj=np.nonzero(B_['K']>.1); fp=np.stack([float(B_['x0'])+bj+.5,float(B_['y0'])+bi+.5],-1)      # the closed trenches beside the old cliff
    for x in np.arange(-3584,3584,S_):
        for y in np.arange(-2560,5632,S_):
            if x+S_<=w[0] or x>=w[2] or y+S_<=w[1] or y>=w[3]: continue
            if wy and not beside(wy,x,y,S_,30.): continue
            if wa and not ((wp[:,0]>x-4)&(wp[:,0]<x+S_+4)&(wp[:,1]>y-4)&(wp[:,1]<y+S_+4)).any(): continue
            i=slice(max(int((y-gy)/2),0),int((y+S_-gy)/2)),slice(max(int((x-gx)/2),0),int((x+S_-gx)/2)); m=c[i]>.3
            cr=((wp[:,0]>x-4)&(wp[:,0]<x+S_+4)&(wp[:,1]>y-4)&(wp[:,1]<y+S_+4)).any()
            fi=((fp[:,0]>x-4)&(fp[:,0]<x+S_+4)&(fp[:,1]>y-4)&(fp[:,1]<y+S_+4)).any()
            wb=((rp[:,0]>x-27)&(rp[:,0]<x+S_+27)&(rp[:,1]>y-27)&(rp[:,1]<y+S_+27)).any()          # beside a road or the railway: the cuttings
            if m.sum()*4<18 and not cr and not fi and not wb or cu and not wb: continue
            near=float(np.min(d[i][m])) if m.any() else 60.; near=min(near,60.) if cr or fi else near; near=min(near,float(d[i].min())) if wb else near; todo.append((x,y,next(k for k,a in enumerate(CLASS) if near<a[0] or k==3)))
    print('cells',len(todo),np.bincount([a[2] for a in todo]),flush=True); cv2.setNumThreads(1); G=Ground(); t=time.time(); R=[]
    with mp.get_context('fork').Pool(4) as p:
        for r in p.imap_unordered(cell,sorted(todo,key=lambda a:a[2]),chunksize=1):
            if r: R.append(r)
            if r and len(R)%100==0: print(len(R),'%.2f M triangles %.1f MB'%(sum(a[6] for a in R)/1e6,sum(a[7] for a in R)/1e6),round(time.time()-t),'s',flush=True)
    old=json.load(open(OUT+'index.json')) if os.path.exists(OUT+'index.json') and len(sys.argv)>2 else {}; [old.pop('c%d_%d'%(round(a[0]),round(a[1])),None) for a in todo]; old.update({r[0]:r[1:] for r in R}); json.dump(old,open(OUT+'index.json','w')); [os.remove(OUT+f) for f in os.listdir(OUT) if f.endswith('.glm') and f[:-4] not in old]; print('done',len(R),'all',len(old),[(k,sum(1 for a in R if a[8]==k),'%.2f M'%(sum(a[6] for a in R if a[8]==k)/1e6)) for k in range(4)],'%.1f MB'%(sum(a[6] for a in old.values())/1e6),round(time.time()-t),'s')
