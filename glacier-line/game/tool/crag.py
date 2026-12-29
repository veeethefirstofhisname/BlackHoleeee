"""real broken rock on every steep wall of the valley, as own models in front of the ground: fine beside the roads, coarser far away.
crag.py make [x0 y0 x1 y1 | water | cuts (everything beside roads and railway) | way NAME ...]"""
import concurrent.futures as cf
import sys; sys.dont_write_bytecode=True; import os; os.environ.setdefault('NUMBA_NUM_THREADS','1'); sys.path.insert(0,__file__.rsplit('/',1)[0]); from model import *; import multiprocessing as mp; from rock import facet,bedded; from noise import _fbm; from scipy.ndimage import map_coordinates as mc,spline_filter as sf
OUT=os.environ.get('CRAGOUT',W0+'b3d/game/pkg/crag/'); S_=64.; CLASS=((20.,.0833,.010,.5),(70.,.25,.065,.5),(220.,.5,.17,1.),(900.,1.,.42,2.))          # up to this distance: spacing, allowed error, grid of the ground it stands on
RING=((4.,2.1),(9.,3.),(18.,5.),(34.,8.),(1e9,12.))          # beside a way: what is nearer than so many metres to it, and the error times this
STEEP=((.16,40.,5),(.5,1e9,4),(1.,1e9,3),(2.,1e9,3))          # for each class: squares of the grid whose sides are longer than this and that lie nearer than so many metres to a way are divided into K x K
LEV=[((12.,12.,24.),2.5,.055,1.25,1),((4.8,4.8,9.0),1.05,.055,1.35,1),((2.6,2.2,1.3),.34,.05,1.2,0),((1.0,.85,.42),.13,.06,1.2,0),((.38,.34,.17),.045,.08,1.2,0)]; BEDS=.15          # limestone lies in layers: the smaller blocks are wider than high
def beds(q,seed,th=.62):
    """the layers themselves: each one stands out a little more or less than the next, over long stretches, with a joint between them that is open here and closed there. Returns height -1..1 and how open the joint is"""
    u=q[:,2]/th+_fbm(q[:,0]*.05,q[:,1]*.05,q[:,2]*.10,3,2.03,.5,seed,0)*1.6; i=np.floor(u); t=u-i; r=lambda k:np.modf(np.abs(np.sin(k*12.9898+seed*.37)*43758.5453))[0]*2-1; m=np.minimum(t,1-t); low=ss(.0,.10,t)
    return r(i)*low+r(i-1)*(1-low),np.exp(-(m*th/.030)**2)*ss(-.10,.25,_fbm(q[:,0]*.22,q[:,1]*.22,i*3.1,3,2.03,.5,seed+5,0))
def relief(P,big,st,n,seed=41):
    """the same rock as the cliff beside the bridge: joint blocks of five sizes, layers, open cracks. Blocks smaller than the grid can show are left out. big, n: how much of the large and of the small blocks. Returns the large shape, the small one, cracks, tone"""
    q=bedded(P); h=np.zeros((2,len(P))); cr=np.zeros(len(P)); tone=np.zeros(len(P))
    for i,(c,a,w,t,b) in enumerate(LEV):
        m=min(c)
        if m<st*2.4: continue
        f,e,j=facet(q,c,seed+i*11,w,t); ck=np.exp(-(e*m/max(.055*m**.55,st*.45))**2); br=ss(-.15,.35,_fbm(q[:,0]/c[0]*.9,q[:,1]/c[1]*.9,q[:,2]/c[2]*.9,3,2.03,.5,seed+90+i,0)+.12); h[1-b]+=(big if b else n)*(a*f-a*.55*ck*br); cr=np.maximum(cr,ck*br*[1.,.95,.8,.6,.45][i]*min(1,.055*m**.55/(st*.45))); tone+=((j>>7)%1000/500.-1)*[.30,.35,.35,.25,.15][i]
    if st<=.17: hb,cb=beds(q,seed+300); h[1]+=n*(BEDS*hb-.05*cb); cr=np.maximum(cr,cb*.75)
    h[0]+=_fbm(q[:,0]*.02,q[:,1]*.02,q[:,2]*.42,4,2.1,.55,seed+7,0)*1.15*big; h[1]+=_fbm(P[:,0]*1.1,P[:,1]*1.1,P[:,2]*1.1,5 if st<.3 else 3,2.1,.55,seed+8,1)*.075; return h[0],h[1],cr,tone
def within(x,lo,hi,k):
    """x kept between two limits, without a crease where it meets them (k: how round)"""
    t=lambda a,b: np.where(np.abs(a-b)<k,(a+b)/2-(a-b)**2/(4*k)-k/4,np.minimum(a,b)); k=np.maximum(k,1e-6); return -t(-t(x,hi),-lo)
LAST=float(os.environ.get('LAST','.4'))
def used(f,n):
    """triangles that count only the points they use, and which points these are"""
    m=np.zeros(n,bool); m[f]=True; us=np.nonzero(m)[0]; rm=np.zeros(n,np.uint32); rm[us]=np.arange(len(us),dtype=np.uint32); return rm[f],us
def cell(q):
    x0,y0,k=q; t=time.time(); _,st,err,gs=CLASS[k]; r=max(1,int(round(gs/st))); st=gs/r; m=int(np.ceil(6/gs)); n=int(round(S_/gs)); X,Y,H,_,_=G.patch(x0-m*gs,y0-m*gs,n+1+2*m,n+1+2*m,gs); p=G.parts; E,B,A=p['crag'],p['big'],p['edge']
    if E[m:-m,m:-m].max()<.3: return None
    N=n*r+1; hs=cv2.GaussianBlur(H.astype(np.float32),(0,0),max(1.5/gs,.6)); r_=max(int(round(1.5/gs)),1); near_=cv2.dilate(E.astype(np.float32),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r_+1,2*r_+1))); F=dict(e=E,b=B,a=A,s=p['blast'],nx=-np.gradient(hs,axis=1)/gs,ny=-np.gradient(hs,axis=0)/gs,g=near_); F={i:a.astype(float) for i,a in F.items()}; H3=sf(H.astype(float),3); ZR=p['zroad'].astype(float)
    # how far inside the rock (+) or outside (-): its edge, the line where the strength is .2, is smoothed, because it comes in steps of half a metre
    c_=int(round(3/st)); i2=m+np.arange(-c_,N+c_)/r; ins=mc(F['e'],np.meshgrid(i2,i2,indexing='ij'),order=1,prefilter=False)>=.2; dt=lambda a: cv2.distanceTransform(a.astype(np.uint8),cv2.DIST_L2,5)*st; D=cv2.GaussianBlur((np.where(ins,np.minimum(dt(ins),3.)-.5*st,.5*st-np.minimum(dt(~ins),3.))).astype(np.float32),(0,0),max(.22/st,.01)).astype(float)
    def surface(I,J):
        """the finished rock at any places of the cell (row and column in the grid of the ground): points, and what the material wants to know"""
        u=lambda a,o=1: mc(a,[I,J],order=o,prefilter=False); e,b,a,nx,ny=[u(F[i]) for i in('e','b','a','nx','ny')]; h0=u(H3,3); s=ss(.05,.5,u(F['s'])); nn=np.stack([nx,ny,np.ones_like(nx)],-1); nn/=np.linalg.norm(nn,axis=-1,keepdims=True); P=np.stack([x0+(J-m)*gs,y0+(I-m)*gs,h0],1)
        wall=np.maximum(.50+.50*ss(1.1,2.3,np.hypot(nx,ny)),.95*s); n=np.minimum(1,np.maximum.reduce([b*wall*1.6,s*.95,.85*ss(.25,.7,e)])); ob,os_,cr,tone=relief(P,b*wall,st,n); amp=np.maximum(np.minimum(1,.50+a/7.),s*np.minimum(1,.6+a/3.)); ob=ob*amp+.85*b; os_=os_*amp          # s: blasted out of the mountain beside a way, rough down to its foot
        # no rock in the road: the large shape keeps two thirds of the way to its edge free, the small blocks may use a part of that
        road=np.maximum(a*.32-.16,-.4); ob=within(ob,-9.,road,.02+.25*np.clip(a,0,1)); os_=os_*ss(-.1,.9,a); w=ss(.05,.75,e); soft=(ob+os_)*w-(.45+1.15*b)*(1-w)
        # the rim of a real wall: the rock begins exactly where the turf ends, its large shape leaves it at 45 degrees at most, upwards or downwards (before, a dark slot stayed open below the turf); blocks, layers and cracks lie on top of that and begin within the first half metre
        d=mc(D,[(I-m)*r+c_,(J-m)*r+c_],order=1,prefilter=False); rim=ss(.4,.9,u(F['g'])); q=np.maximum(d,0); o=soft*(1-rim)+np.where(d>0,within(ob,np.minimum(-.05-.8*q,road-.02),np.minimum(-.05+q,road),.02+.6*np.minimum(q,.8))+os_*ss(-.05,.55,d),np.maximum(-.05+3*d,-(.45+1.15*b)))*rim
        o=np.minimum(o,np.maximum(a*.70-.10,-.4)); V=P+nn*o[:,None]; zr=mc(ZR,[I,J],order=0,prefilter=False); V[:,2]=np.where(a<4,np.minimum(V[:,2],np.maximum(h0,zr-.25+.2*a)),V[:,2]); dz,iz=G.net.kb.query(P[:,:2]); wet=np.where(dz<14.,ss(3.2,.5,V[:,2]-G.net.B[iz,2]+dz*.15),0.)
        return V,o,np.stack([np.zeros(len(o))]*4+[tone,cr*np.minimum(1,.3+amp),np.zeros(len(o)),wet],1),np.hypot(a,np.maximum(V[:,2]-zr-1.5,0))
    def many(I,J,out=None,most=250000):          # in portions: a high wall has ten million points, and all their noises at once would need four gigabytes. out: arrays that take the results
        n=len(I); out=out or [np.empty((n,3)),np.empty(n,np.float32),np.empty((n,8),np.float32),np.empty(n,np.float32)]
        for a in range(0,n,most):
            for to,x in zip(out,surface(I[a:a+most],J[a:a+most])): to[a:a+most]=x
        return out
    I,J=np.meshgrid(m+np.arange(N)/r,m+np.arange(N)/r,indexing='ij'); on=mc(F['e'],[I,J],order=1,prefilter=False)>.02; v_,o,l_,w_=many(I[on],J[on]); V=np.zeros((N,N,3)); V[on]=v_; Z=np.zeros((N,N),np.float32); Z[on]=o; soft_=cv2.GaussianBlur(Z,(0,0),max(1.1/st,.8)).astype(float); l_[:,6]=np.clip((soft_[on]-o)/.55,-1,1); L=np.zeros((N,N,8),np.float32); L[on]=l_; way=np.full((N,N),99.,np.float32); way[on]=w_; del v_,o,l_,w_
    # triangles where rock is
    idx=np.arange(N*N).reshape(N,N); C4=lambda a:(a[:-1,:-1],a[:-1,1:],a[1:,1:],a[1:,:-1]); ok=np.logical_and.reduce(C4(on)); V=V.reshape(-1,3); L=L.reshape(-1,8); way=way.ravel()
    def two(a,b,c,d,V,most=1000000):
        got=[]
        for i in range(0,len(a),most): a_,b_,c_,d_=[q_[i:i+most].astype(np.int32) for q_ in(a,b,c,d)]; s=np.linalg.norm(V[a_]-V[c_],axis=1)<=np.linalg.norm(V[b_]-V[d_],axis=1); got+=[np.stack([a_,b_,c_],-1)[s],np.stack([a_,c_,d_],-1)[s],np.stack([a_,b_,d_],-1)[~s],np.stack([b_,c_,d_],-1)[~s]]
        return np.concatenate(got)
    qa,qb,qc,qd=[a[ok] for a in C4(idx)]
    if len(qa)<10: return None
    fine=np.zeros(len(qa),bool)
    q=np.stack([qa,qb,qc,qd],1); long_,reach_,K=STEEP[k]; e_=np.maximum.reduce([np.linalg.norm(V[q[:,i]]-V[q[:,j]],axis=1) for i,j in((0,1),(1,2),(2,3),(3,0))]); fine=(e_>long_)&(way[q].min(1)<reach_)
    f=[two(qa[~fine],qb[~fine],qc[~fine],qd[~fine],V)] if (~fine).any() else []
    if fine.any():          # a steep wall seen from above is narrow: with the points of the grid alone they lie half a metre apart from top to bottom, and every ledge becomes a curtain. Each of these squares gets K x K of its own
        R_,C_=np.nonzero(ok); R_,C_=R_[fine].astype(np.int32),C_[fine].astype(np.int32); n1=N*K+1; g=np.arange(K+1,dtype=np.int32); ii=lambda s:R_[s][:,None,None]*K+g[None,:,None]+0*g[None,None,:]; jj=lambda s:C_[s][:,None,None]*K+0*g[None,:,None]+g[None,None,:]; key=ii(slice(None))*n1+jj(slice(None))          # at most (768*5+1)^2 places: 32 bits are enough
        isf=np.zeros((N+1,N+1),bool); isf[R_+1,C_+1]=True          # is the square (row, column) one of them (shifted by one)
        edge=lambda di,dj: ~isf[R_+1+di,C_+1+dj]; ri,rj=np.round(g/K).astype(np.int32)*K,np.round(g/K).astype(np.int32)*K          # beside a coarse square the points in between fall onto the nearest corner, so nothing opens
        for sel,row,col in((edge(-1,0),0,None),(edge(1,0),K,None),(edge(0,-1),None,0),(edge(0,1),None,K)):
            if row is not None: key[sel,row,:]=ii(sel)[:,row,:]*n1+C_[sel][:,None]*K+rj[None,:]
            else: key[sel,:,col]=(R_[sel][:,None]*K+ri[None,:])*n1+jj(sel)[:,:,col]
        inv,uk=used(key,n1*n1); ui,uj=uk//n1,uk%n1; old=(ui%K==0)&(uj%K==0); num=np.zeros(len(uk),np.int32); num[old]=(ui[old]//K)*N+uj[old]//K; num[~old]=N*N+np.arange((~old).sum())
        n_=int((~old).sum()); V,L,way=[np.concatenate([q_,np.empty((n_,)+q_.shape[1:],q_.dtype)]) for q_ in(V,L,way)]; s=slice(N*N,None); o=np.empty(n_,np.float32); many(m+ui[~old]/(K*r),m+uj[~old]/(K*r),(V[s],o,L[s],way[s])); L[s,6]=np.clip((mc(soft_,[ui[~old]/K,uj[~old]/K],order=1,prefilter=False)-o)/.55,-1,1); del key,uk,ui,uj,old,o; num=num[inv]; del inv; a=[num[:,:-1,:-1].ravel(),num[:,:-1,1:].ravel(),num[:,1:,1:].ravel(),num[:,1:,:-1].ravel()]; del num; g=two(*a,V); del a; f.append(g[(g[:,0]!=g[:,1])&(g[:,1]!=g[:,2])&(g[:,2]!=g[:,0])])
    f=np.concatenate(f); f,us=used(f,len(V)); V=V[us]; L=L[us]; way=way[us]; no=np.zeros((len(V),3))
    for i in range(0,len(f),3000000): g=f[i:i+3000000]; c=np.cross(V[g[:,1]]-V[g[:,0]],V[g[:,2]]-V[g[:,0]]); no+=np.stack([np.bincount(g.ravel(),np.repeat(c[:,j],3),len(V)) for j in range(3)],1)
    no/=np.linalg.norm(no,axis=1,keepdims=True)+1e-12; at=np.array([x0+S_/2,y0+S_/2,0.]); v=(V-at).astype(np.float32); no=no.astype(np.float32); L=L.astype(np.float32,copy=False); del V; wv=np.full(8,.02,np.float32); wv[5]=.05; wv[6]=.04
    def thin(f,e):
        if len(f)<4: return f
        if len(f)>2000000:          # in two halves, or the simplifier alone would need three gigabytes; their seam goes in the last pass
            x=v[f[:,0]]; i=int(np.argmax(np.ptp(x,axis=0))); s=x[:,i]<np.median(x[:,i]); del x; return np.concatenate([thin(f[s],e),thin(f[~s],e)])
        g,us=used(f,len(v)); out=np.empty(f.size,np.uint32); rr=np.zeros(1,np.float32); kk=mo.simplify_with_attributes(out,g.reshape(-1).copy(),v[us],L[us],wv*(e/.03)**.7,target_index_count=0,target_error=e,options=mo.SIMPLIFY_LOCK_BORDER|mo.SIMPLIFY_ERROR_ABSOLUTE,result_error=rr); return us[out[:kk].reshape(-1,3)].astype(np.uint32)
    if k: f=thin(f,err)
    else: g=np.searchsorted([q_[0] for q_ in RING],way[f].min(1)); f=np.concatenate([thin(f[g==i],err*e) for i,(_,e) in enumerate(RING)]); f=thin(f,err*RING[int(g.min())][1]*LAST) if LAST else f          # the nearer it is to the way, the finer. The rings were cut apart along rows of tiny triangles: the last pass over everything takes these away
    us=np.unique(f); rm=np.zeros(len(v),np.int64); rm[us]=np.arange(len(us)); f=rm[f]; v,no,L=v[us],no[us],L[us]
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
    part=OUT+'part.jsonl'; R=[json.loads(a) for a in open(part)] if os.environ.get('RESUME') and os.path.exists(part) else []; got={(a[1],a[2]) for a in R}; whole=len(todo); log=open(part,'a' if R else 'w')          # RESUME=1: goes on where it was stopped
    print('cells',whole,np.bincount([a[2] for a in todo]),'already there',len(R),flush=True); cv2.setNumThreads(1); G=Ground(); t=time.time(); work=[a for a in todo if (a[0],a[1]) not in got]
    with cf.ProcessPoolExecutor(int(os.environ.get('N','4')),mp_context=mp.get_context('fork')) as p:          # not a Pool: that one waits for ever when the system has ended a worker, this one stops with an error, and RESUME=1 goes on
        for r in(j.result() for j in cf.as_completed([p.submit(cell,a) for a in sorted(work,key=lambda a:a[2])])):
            if r: R.append(r); log.write(json.dumps(r)+'\n'); log.flush()
            if r and len(R)%100==0: print(len(R),'%.2f M triangles %.1f MB'%(sum(a[6] for a in R)/1e6,sum(a[7] for a in R)/1e6),round(time.time()-t),'s',flush=True)
    old=json.load(open(OUT+'index.json')) if os.path.exists(OUT+'index.json') and len(sys.argv)>2 else {}; [old.pop('c%d_%d'%(round(a[0]),round(a[1])),None) for a in todo]; old.update({r[0]:r[1:] for r in R}); json.dump(old,open(OUT+'index.json','w')); [os.remove(OUT+f) for f in os.listdir(OUT) if f.endswith('.glm') and f[:-4] not in old]; log.close(); os.remove(part); print('done',len(R),'all',len(old),[(k,sum(1 for a in R if a[8]==k),'%.2f M'%(sum(a[6] for a in R if a[8]==k)/1e6)) for k in range(4)],'%.1f MB'%(sum(a[6] for a in old.values())/1e6),round(time.time()-t),'s')
