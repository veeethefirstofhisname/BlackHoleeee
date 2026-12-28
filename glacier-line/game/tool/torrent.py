"""the stream through the whole valley: bed with steps and pools, boulders, and water that really flows (simulated), cut into pieces
torrent.py bed        the bed as a map that ground.py cuts into the valley
torrent.py sim        boulders and flow (some minutes on all cores)
torrent.py mesh       pieces for the game and the list of boulders
torrent.py level      height of the water for the wet stones beside it; then tiles.py make water, crag.py make water, track.py holes"""
import sys,os; sys.dont_write_bytecode=True; os.environ.setdefault('NUMBA_NUM_THREADS','1'); sys.path.insert(0,__file__.rsplit('/',1)[0]); from ground import *; import time,json,glm; from scipy.ndimage import gaussian_filter1d,gaussian_filter
W0='/tmp/claude-0/s/952884577171/scratchpad/'; PK=W0+'b3d/game/pkg/'; PL=W0+'b3d/game/place/'; sys.path.insert(0,W0+'b3d/py'); from noise import ridged
DXS=.2; HALF=7.; WS=np.arange(-HALF,HALF+.01,DXS); HIN,UIN=.55,2.4; PARTS=dict(up=(1700.,3428.),down=(3706.,6292.))
def axis():
    """middle line every 20 cm: place, direction, right side, level of the water"""
    c=np.load(V+'stream.npy').copy(); e=c[-1]-c[-6]; e/=np.hypot(*e[:2]); c=np.concatenate([c,[[c[-1,0]+e[0]*k,c[-1,1]+e[1]*k,min(c[-1,2],0)] for k in(4,8,12,16,20,24)]]); s=np.r_[0,np.cumsum(np.hypot(*np.diff(c[:,:2],axis=0).T))]; u=np.arange(0,s[-1],DXS); P=np.stack([gaussian_filter1d(np.interp(u,s,c[:,i]),k/DXS,mode='nearest') for i,k in((0,2.2),(1,2.2),(2,5.))],-1); P[:,2]=np.minimum.accumulate(P[:,2]); t=np.gradient(gaussian_filter1d(P[:,:2],1.5/DXS,axis=0,mode='nearest'),axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); return u,P,t,np.stack([t[:,1],-t[:,0]],-1)
def design(tag):
    """bed without boulders on the grid (along, across)"""
    u,P,t,r=axis(); a,b=PARTS[tag]; k=(u>=a-22)&(u<=b); s=u[k]; P,t,r=P[k],t[k],r[k]; g=np.random.default_rng(dict(up=3,down=4)[tag]); L=P[:,2].copy()
    L+=(.85*ss(3360,3425,s) if tag=='up' else 1.75*(1-ss(3712,3790,s)))
    if tag=='down': L=np.where(s>6225,np.maximum(L,.05),L)
    slope=np.clip(-np.gradient(gaussian_filter1d(L,14/DXS,mode='nearest'),DXS),0,.4); z=L.copy(); pool=np.zeros(len(s)); x=s[0]
    while x<s[-1]:                                                                   # steps: long and low where it is flat, short and high where it is steep
        i=np.searchsorted(s,x); sl=max(slope[min(i,len(s)-1)],.004); l=g.uniform(8,17)*np.clip((.09/sl)**.35,.7,1.7); j=min(np.searchsorted(s,x+l),len(s)-1)
        if j-i<4: break
        q=(s[i:j]-s[i])/(s[j]-s[i]); w=g.uniform(.26,.60); dz=L[j]-L[i]; z[i:j]=L[i]+dz*(.24*q+.76*ss(1-w,1.,q)); pool[i:j]=ss(0,.18,q)*ss(1-w*.6,.18,q)*g.uniform(.5,1.); x+=l
    z=gaussian_filter1d(z,.5/DXS); S,Wm=np.meshgrid(s,WS,indexing='ij'); nar=np.interp(slope,[.01,.05,.12,.25],[1.02,.92,.80,.70]); wl=HALF*nar*(.70+.34*fbm(s,s*0,scale=9.,oct=3,seed=41)); wr=HALF*nar*(.70+.34*fbm(s,s*0+50,scale=9.,oct=3,seed=42)); side=np.where(Wm<0,-Wm/wl[:,None],Wm/wr[:,None]); B=z[:,None]-.72-pool[:,None]*HIN*1.1*(1-np.minimum(side,1)**2)+1.28*(1-np.exp(-HIN*2.2*np.maximum(side-.25,0)**2.2/1.28))+fbm(S*.5,Wm*.8,scale=4.,oct=4,seed=43)*HIN*.95+fbm(S,Wm,scale=.9,oct=3,seed=44)*HIN*.22
    if tag=='down': m=ss(6215,6262,s)[:,None]; B=B*(1-m)+np.minimum(B,-.75-.09*np.maximum(S-6240,0)+.10*np.abs(Wm)**1.3*(1-ss(6262,6285,S)))*m
    return dict(s=s,P=P,t=t,r=r,z=z,L=L,B=B,side=side,wl=wl,wr=wr)
def bed():
    """map in steps of half a metre: height, weight, and how much of the old ground may stand above it"""
    D={k:design(k) for k in PARTS}; A=np.concatenate([d['P'][:,:2] for d in D.values()]); x0,y0=np.floor(A.min(0)-18); nx,ny=((np.ceil(A.max(0)+18)-[x0,y0])*2+1).astype(int); H=np.zeros((ny,nx),np.float32); K=np.zeros_like(H); TT=np.zeros_like(H); AA=np.zeros_like(H); X,Y=np.meshgrid(x0+np.arange(nx)*.5,y0+np.arange(ny)*.5)
    for tag,d in D.items():
        a,b=PARTS[tag]; k=cKDTree(d['P'][:,:2]); q=np.stack([X.ravel(),Y.ravel()],-1); D_,i=k.query(q,distance_upper_bound=15.); m=np.isfinite(D_); i=i[m]; e=q[m]-d['P'][i,:2]; al=(e*d['t'][i]).sum(1); w=(e*d['r'][i]).sum(1); f=i+al/DXS; j=(np.clip(w,-HALF,HALF)+HALF)/DXS; Bs=gaussian_filter(d['B'],.35/DXS); h=map_coordinates(Bs,[f,j],order=1,mode='nearest'); sd=map_coordinates(d['side'],[f,j],order=1,mode='nearest'); s=d['s'][0]+f*DXS; wm=np.where(w<0,d['wl'][i],d['wr'][i]); W=(1-ss(8.5,14.5,np.abs(w)))*ss(a-22,a-6 if tag=='up' else a+8,s)*(1-ss(b-12,b,s) if tag=='up' else 1.); r,c=np.divmod(np.flatnonzero(m),nx); new=W>K[r,c]; r,c=r[new],c[new]; H[r,c]=h[new]; K[r,c]=W[new]; TT[r,c]=ss(.72,1.12,sd[new]); AA[r,c]=np.maximum(np.abs(w[new])-.86*wm[new],0)
    from scipy.ndimage import distance_transform_edt; i=distance_transform_edt(K<=0,return_distances=False,return_indices=True); H,TT,AA=H[tuple(i)],TT[tuple(i)],AA[tuple(i)]                    # carried on outside, so that nothing is mixed with zero at the rim
    np.savez_compressed(V+'creek_bed.npz',H=H,K=K,T=TT,A=AA,x0=x0,y0=y0,st=.5); print('bed',H.shape,'cells',int((K>0).sum()),{k:('length',round(len(d['s'])*DXS),'level',d['L'][0].round(1),d['L'][-1].round(1)) for k,d in D.items()})
_G=None
def real(d):
    """height of the finished ground on the grid of the stream, and the free distance to roads"""
    X=d['P'][:,0][:,None]+d['r'][:,0][:,None]*WS; Y=d['P'][:,1][:,None]+d['r'][:,1][:,None]*WS; Z=np.zeros(X.shape); E=np.zeros(X.shape); C=64.; ce=np.stack([np.floor(X/C),np.floor(Y/C)],-1).astype(int); u=np.unique(ce.reshape(-1,2),axis=0)
    for a,b in u:
        m=(ce[...,0]==a)&(ce[...,1]==b); _,_,H,_,_=_G.patch(a*C-1,b*C-1,133,133,.5); f=[(Y[m]-b*C+1)/.5,(X[m]-a*C+1)/.5]; Z[m]=map_coordinates(H,f,order=1); E[m]=map_coordinates(_G.parts['edge'],f,order=1)
    return X,Y,Z,E
def boulders(tag,d,X,Y,E):
    """big ones in the bed, crowds on the steps, a rim along both banks; nothing on roads or at the feet of bridges"""
    g=np.random.default_rng(dict(up=13,down=14)[tag]); s=d['s']; L=s[-1]-s[0]; piers=[]; q=np.load(PL+'bridges.npz')
    for k in q.files:
        if 'pier' in k or 'impost' in k: piers.append(q[k][:,:2,3])
    kp=cKDTree(np.concatenate(piers)); hw=np.minimum(d['wl'],d['wr'])
    def big(md,sg,lo,hi,dens,off,spread): n=int(L*dens); bs=g.uniform(0,L,n); i=np.clip((bs/DXS).astype(int),0,len(s)-1); bw=(g.choice([-1,1],n)*(hw[i]*(off+np.abs(g.normal(0,spread,n))))) if off>0 else g.uniform(-1,1,n)*hw[i]*spread; return bs,np.clip(bw,-HALF+.3,HALF-.3),np.exp(g.normal(np.log(md),sg,n)).clip(lo,hi)
    A=[big(.56,.45,.24,1.8,.55,0,.80),big(.82,.42,.38,2.2,.70,.80,.26)]; bs,bw,r_=(np.concatenate(a) for a in zip(*A)); i=np.clip((bs/DXS).astype(int),0,len(s)-1); j=np.clip(((bw+HALF)/DXS).astype(int),0,len(WS)-1); p=np.stack([X[i,j],Y[i,j]],-1); ok=(E[i,j]>.5+r_)&(kp.query(p)[0]>1.6+r_)&(s[i]<6262)&(s[i]>PARTS[tag][0]-20); o=np.argsort(-r_); cell={}; kept=[]
    for a in o:
        if not ok[a]: continue
        c=tuple((p[a]//4).astype(int)); near=[b for u in(-1,0,1) for v in(-1,0,1) for b in cell.get((c[0]+u,c[1]+v),[])]
        if all(np.hypot(*(p[a]-p[b]))>(r_[a]+r_[b])*.80 for b in near): kept.append(a); cell.setdefault(c,[]).append(a)
    return bs[kept],bw[kept],r_[kept],p[kept],i[kept],j[kept],g
def job(a):
    """one reach: overlaps the one above, so that both can be blended"""
    from swe import flow; import hashlib
    tag,k,B=a; h=hashlib.md5(B.tobytes()).hexdigest(); fn=V+'reach/%s_%d.npz'%(tag,k)
    if os.path.exists(fn):
        q=np.load(fn)
        if str(q['h'])==h: return tag,k,q['w'],q['u'],q['v'],q['F']
    for cfl in(.22,.11,.05):
        try: w,u,v,F,_=flow(B,DXS,11.5,HIN,UIN,man=.045,tau=2.0,gain=1.9,vm=7.,cfl=cfl)
        except ZeroDivisionError: print('  again with smaller steps',tag,k,flush=True); continue
        if np.isfinite(w).all() and np.isfinite(F).all(): break
        print('  not a number, again',tag,k,flush=True)
    np.savez(fn,h=h,w=w,u=u,v=v,F=F); return tag,k,w,u,v,F
def sim():
    global _G; os.makedirs(V+'reach',exist_ok=True); import multiprocessing as mp; t0=time.time(); _G=Ground(); D={}; J=[]; STEP=int(120/DXS); UP,DN=int(18/DXS),int(8/DXS)
    for tag in PARTS:
        d=design(tag); X,Y,Z,E=real(d); B=np.maximum(d['B'],Z-.02); bs,bw,r_,p,i,j,g=boulders(tag,d,X,Y,E); S=(d['s']-d['s'][0])[:,None]; bz=np.maximum(B[i,j],d['z'][i]-HIN*1.2)+r_*g.uniform(.10,.42,len(r_))
        for a in range(len(bs)):
            r=r_[a]; i0,i1=max(int((bs[a]-r)/DXS)-1,0),min(int((bs[a]+r)/DXS)+2,len(S)); d2=((S[i0:i1]-bs[a])**2+(WS[None]-bw[a])**2)/(r*.93)**2; B[i0:i1]=np.where(d2<1,np.maximum(B[i0:i1],bz[a]+r*.86*np.sqrt(np.maximum(1-d2,0))),B[i0:i1])
        B[:3]=B[3]; D[tag]=dict(d=d,X=X,Y=Y,Z=Z,E=E,B=B,st=np.c_[p,bz-.02,g.integers(0,5,len(p)),r_/1.05,g.uniform(0,6.283,len(p)),g.normal(0,.22,len(p)),g.normal(0,.22,len(p))]); n=len(S); K=max(int(round(n/STEP)),1); cut=np.linspace(0,n,K+1).astype(int); D[tag]['cut']=cut
        for k in range(K): J.append((tag,k,B[max(cut[k]-UP,0):min(cut[k+1]+DN,n)].copy()))
    print('reaches',len(J),'boulders',{k:len(v['st']) for k,v in D.items()},round(time.time()-t0),'s',flush=True); R={}
    with mp.get_context('spawn').Pool(4) as pool:
        for tag,k,*o in pool.imap_unordered(job,J): R[tag,k]=o; print('  reach',tag,k,round(time.time()-t0),'s',flush=True)
    for tag,e in D.items():
        n=len(e['B']); cut=e['cut']; O=np.zeros((4,)+e['B'].shape); Q=np.zeros((n,1))
        for k in range(len(cut)-1):
            a,b=max(cut[k]-UP,0),min(cut[k+1]+DN,n); x=np.arange(a,b); w=(ss(cut[k]-DN,cut[k]+DN,x) if k else np.ones(b-a))*(1-ss(cut[k+1]-DN,cut[k+1]+DN,x) if k<len(cut)-2 else 1.); w=np.maximum(w,1e-6 if (k==0) else 0)[:,None]; Q[a:b]+=w
            for q in range(4): O[q,a:b]+=R[tag,k][q]*w
        O/=np.maximum(Q,1e-9); np.savez(V+'creek_%s.npz'%tag,w=O[0].astype(np.float32),u=O[1].astype(np.float32),v=O[2].astype(np.float32),F=O[3].astype(np.float32),B=e['B'].astype(np.float32),X=e['X'],Y=e['Y'],Z=e['Z'],E=e['E'],s=e['d']['s'],t=e['d']['t'],r=e['d']['r'],stones=e['st']); h=O[0]-e['B']; print(tag,'wet %.1f m wide'%((h>.03).sum(1).mean()*DXS),'depth',np.percentile(h[h>.03],[10,50,90]).round(2),'speed',np.percentile(np.hypot(O[1],O[2])[h>.03],[10,50,90]).round(1),'foam',np.percentile(O[3][h>.03],[10,50,90]).round(2))
    print('done',round(time.time()-t0),'s')
CUT=(3428.,3708.); LAY=['S','psi','foam','dep','spd','lake']; CST=[1/128.,1/128.,1/64.,1/64.,1/64.,1/32.,1/16.,1/32.]
big=lambda A,o=0:cv2.resize(A.astype(np.float32),None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC if o else cv2.INTER_LINEAR)
def trickles(w,h,wt):
    """thin strands less than a metre wide that run down a bank, more than 35 cm above the water of their stretch: left over from the flood at the start of the simulation"""
    from scipy.ndimage import binary_opening,binary_dilation
    y,x=np.mgrid[-2:3,-2:3]; disc=x*x+y*y<=5; n=len(w); m=wt&(h>.2); l=np.array([np.median(w[i][m[i]]) if m[i].any() else np.nan for i in range(n)]); k=np.flatnonzero(np.isfinite(l)); l=gaussian_filter1d(np.interp(np.arange(n),k,l[k]),1.2/DXS,mode='nearest'); wide=binary_dilation(binary_opening(wt,disc),disc); o=(w>l[:,None]+.35)&~wide&(h<.30)&wt; print('  strands on the banks taken away: %.1f m2 of %.0f'%(o.sum()*DXS**2,wt.sum()*DXS**2)); return o
def calm(q):
    """the same for the water of the film, which is no grid: its squares without the thin strands on the banks and without lost puddles"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    P=np.stack([q['x'],q['y']],-1); f=q['f']; w=np.flatnonzero(q['dep']>.0); s=q['s']; b=np.floor((s-s.min())/.4).astype(int); n=b.max()+1; l=np.full(n,np.nan); d=np.flatnonzero(q['dep']>.2); o=d[np.lexsort((q['z'][d],b[d]))]; i,c=np.unique(b[o],return_counts=True); a=np.r_[0,np.cumsum(c)[:-1]]; l[i]=q['z'][o[a+c//2]]; k=np.flatnonzero(np.isfinite(l)); l=gaussian_filter1d(np.interp(np.arange(n),k,l[k]),3.,mode='nearest')
    high=q['z']>l[b]+.18; thin=np.zeros(len(P),bool); t=cKDTree(P[w]); i=np.flatnonzero(high&(q['dep']<.35)); r=t.query_ball_point(P[i],.55,return_length=True); g=w[np.random.default_rng(3).integers(0,len(w),4000)]; full=np.percentile(t.query_ball_point(P[g],.55,return_length=True),60); thin[i]=r<.80*full
    keep=thin[f].sum(1)<2; g=f[keep]; e=np.concatenate([g[:,[0,1]],g[:,[1,2]],g[:,[2,3]]]); lab=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(len(P),)*2),directed=False)[1][g[:,0]]; m=np.bincount(lab)[lab]>1500; print('  water of the film: squares',len(f),'strands taken away',int((~keep).sum()),'puddles',int((~m).sum())); return g[m]
def shore(v,f,lock):
    """the outer edge of a water surface goes into the ground, the last 60 cm before it bend down with it (more where it stands high: there it falls over in white foam); not where another piece goes on (lock), not round the boulders in it, and at most 2.8 m. Gives the points and how much foam belongs there"""
    import sys as s_,os; s_.path.insert(0,os.path.dirname(os.path.abspath(__file__))); s_.modules.pop('roads',None); from roads import height
    e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1); from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; u,n=np.unique(e,axis=0,return_counts=True); u=u[n==1]; b,i=np.unique(u,return_inverse=True); i=i.reshape(-1,2); k,part=connected_components(coo_matrix((np.ones(len(i)),(i[:,0],i[:,1])),(len(b),len(b))),directed=False); far=np.bincount(part[i[:,0]],np.linalg.norm(v[u[:,0]]-v[u[:,1]],axis=1),k); b=b[far[part]>25]; b=b[~lock[b]]; g=height()(v[b,0],v[b,1]); ok=np.isfinite(g); b,g=b[ok],g[ok]; up=v[b,2]-g; d=np.where(up<2.8,np.minimum(g-.05-v[b,2],0),0); far=.6+.55*np.maximum(-d-.7,0); print('  edge of the film water: corners',len(b),'hang more than 5 cm above the ground',int((up>.05).sum()),'most %.2f'%up.max())
    q,i=cKDTree(v[b,:2]).query(v[:,:2],k=12,distance_upper_bound=1.8); m=np.isfinite(q); i=np.where(m,i,0); w=np.where(m,np.clip(1-q/far[i],0,1),0); o=v.copy(); o[:,2]+=(d[i]*w**2).min(1); o[lock]=v[lock]; foam=(np.sqrt(w)*ss(.45,1.1,-d[i])).max(1); foam[lock]=0; return o,foam
def raster(tag):
    """the simulated water on a grid twice as fine, ready to become a surface; carried on below stones and banks where it is dry"""
    q=np.load(V+'creek_%s.npz'%tag); w,u,v,F,B,Zt=(q[k].astype(np.float64) for k in('w','u','v','F','B','Z')); s,h=q['s'],np.maximum(w-B,0); flux=np.maximum(h*u,0)*DXS; tot=gaussian_filter1d(flux.sum(1),6/DXS,mode='nearest'); psi=np.cumsum(flux,1)-flux/2; psi=psi/np.maximum(np.maximum(tot,flux.sum(1)),1e-6)[:,None]*2*HALF*.8
    from scipy.ndimage import label; cs=np.abs(np.gradient(gaussian_filter(np.maximum(B,Zt),.6),DXS,axis=1)); wt=(h>.045)&~((h<.22)&(cs>.95))&~((h<.09)&(cs>.55)); deep=(wt&(h>.2)).astype(float); gd=gaussian_filter(deep,3.); lv2=gaussian_filter(w*deep,3.)/np.maximum(gd,1e-4); wt&=~((h*np.hypot(u,v)<.14)&(h<.25)&(gd>.02)&(w>lv2+.18)); wt&=~trickles(w,h,wt); lb,_=label(wt,np.ones((3,3))); sz=np.bincount(lb.ravel()); sz[0]=0; wt&=sz[lb]>90; h=np.where(wt,h,0); wet=wt.astype(float); g=gaussian_filter(wet,1.6); lev=gaussian_filter(np.where(wet>0,w,0),1.6)/np.maximum(g,1e-3); w2=np.where(wet>0,w,np.where(g>.03,np.minimum(lev,np.minimum(B,Zt)-.10),np.minimum(B,Zt)-.45)); under=(wet==0)&(B>Zt+.12)&(g>.03); w2=np.where(under,np.minimum(lev,B-.02),w2)   # inside a boulder the level just goes on
    S,Wm=np.meshgrid(s,WS,indexing='ij'); o={k:big(a) for k,a in dict(X=q['X'],Y=q['Y'],s=S,W=Wm,foam=np.clip(F,0,1.2)*wet,h=np.where(wet>0,h,-.05),spd=np.where(wet>0,np.hypot(u,v)*np.sign(u+1e-6),0),gr=np.minimum(B,Zt)).items()}; o['X'],o['Y']=big(q['X']-q['X'][0,0]).astype(float)+q['X'][0,0],big(q['Y']-q['Y'][0,0]).astype(float)+q['Y'][0,0]; o['s']=cv2.resize((S-s[0]).astype(np.float32),None,fx=2,fy=2).astype(float)+s[0]; o['psi']=big(psi); o['S']=o['s'].copy(); z=big(w2,1).astype(float)
    tb=fbm(o['s']*.9,o['psi']*3.2,scale=1.,oct=5,seed=11); tr=ridged(o['s']*1.3,o['psi']*2.2,scale=1.,oct=5,seed=12)-.45; am=(.08+.62*np.clip(o['foam'],0,1))*ss(0,.14,o['h']); o['z']=z+(tb*.13+tr*.10)*am; o['dep']=np.where(o['h']>0,np.minimum(o['z']-o['gr'],o['h']+.25),o['h']); o['lake']=np.zeros_like(z); return o
def film():
    """the water at the great bridge, simulated for the film, brought to the same form"""
    q=np.load(GEO+'stream.npz'); v=q['v'].astype(float); u,P,t,r=axis(); k=cKDTree(P[:,:2]); d,i=k.query(v[:,:2]); s=u[i]+((v[:,:2]-P[i,:2])*t[i]).sum(1); vel=q['vel']; d,j=cKDTree(vel[:,2:4]).query(v[:,:2]); spd=np.where(d<.3,(vel[j,:2]*t[i]).sum(1),0.); wr=np.where(d<.2,vel[j,4],v[:,2]); z=np.where((d<.2)&(np.abs(wr-v[:,2])<.6),.5*v[:,2]+.5*wr,v[:,2]); a=(np.abs(P[:,1]-v[0,1])).argmin(); S0=np.median(s-q['flow'][:,0]); return dict(x=v[:,0],y=v[:,1],z=z,f=q['f'],s=s,S=q['flow'][:,0]+S0,psi=2*6.6*.8-q['flow'][:,1],foam=q['foam'],dep=q['dep'],spd=spd,lake=np.zeros(len(v)),stones=q['stones'])
def join(o,a,row,length,src,up):
    """makes the grid o meet the points src along one row: height, pattern, foam; the correction fades within some metres"""
    from scipy.interpolate import LinearNDInterpolator
    x,y=o['X'][row],o['Y'][row]; m=np.abs(src['s']-o['s'][row,0])<1.2; m&=src['dep']>.0; Q=LinearNDInterpolator(np.c_[src['x'][m],src['y'][m]],np.stack([src[k][m] for k in('z','S','psi','foam','spd')],-1))(np.c_[x,y]); ok=~np.isnan(Q[:,0])&(o['h'][row]>.0); W=o['W'][row]; e=ss(0,length,(o['s']-o['s'][row,0])*(1 if up else -1)); print('  join at',round(o['s'][row,0],1),'points',int(ok.sum()),'height steps',np.percentile(Q[ok,0]-o['z'][row][ok],[5,50,95]).round(2))
    for k,n in enumerate(('z','S','psi','foam','spd')): d=np.interp(W,W[ok],gaussian_filter1d(Q[ok,k]-o[n][row][ok],3,mode='nearest')); o[n]=o[n]+d[None]*(1-e)
    return o
def surface(name,v,no,C,f,IX,OUT,MO,err=.004):
    """one piece: fewer triangles where the water is smooth"""
    import model
    o=MO.simplify_with_attributes; out=np.empty(f.size,np.uint32); rr=np.zeros(1,np.float32); at=np.floor(v.min(0)); vv=(v-at).astype(np.float32); A=np.c_[no,C[:,2],C[:,4]/6].astype(np.float32); k=o(out,f.astype(np.uint32).reshape(-1).copy(),vv,A.copy(),np.r_[np.full(3,.020),.03,.03].astype(np.float32),target_index_count=0,target_error=err,options=MO.SIMPLIFY_LOCK_BORDER|MO.SIMPLIFY_ERROR_ABSOLUTE,result_error=rr); f=out[:k].reshape(-1,3); L=np.zeros((len(v),8),np.float32); S0=64*np.floor(C[:,0].min()/64); L[:,0]=C[:,0]-S0; L[:,1]=C[:,1]; L[:,4:8]=C[:,2:6]
    b=glm.write(OUT+name+'.glm',vv,no,L,f,[['stream_game',0,len(f)]],step=.002,nbit=11,cstep=CST,name=name,lib='water_game',kind='water',at=at.tolist()); u=np.unique(f); IX[name]=[*np.round([*v[u].min(0),*v[u].max(0)],1).tolist(),len(f),b]; return len(f),b
def turn(st):
    """x,y,z,kind,size,turn,lean,lean -> 3x4 matrices"""
    a,b,c=st[:,6],st[:,7],st[:,5]; ca,sa,cb,sb,cc,sc=np.cos(a),np.sin(a),np.cos(b),np.sin(b),np.cos(c),np.sin(c); R=np.stack([np.stack([cc*cb,cc*sb*sa-sc*ca,cc*sb*ca+sc*sa],-1),np.stack([sc*cb,sc*sb*sa+cc*ca,sc*sb*ca-cc*sa],-1),np.stack([-sb,cb*sa,cb*ca],-1)],1)*st[:,4,None,None]; return np.concatenate([R,st[:,:3,None]],2)
def mesh():
    import meshoptimizer as MO; t0=time.time(); OUT=PK+'water/'; os.makedirs(OUT,exist_ok=True); [os.remove(OUT+f) for f in os.listdir(OUT)]; IX={}; old=film(); g=np.random.default_rng(5); ST=[old['stones'][np.zeros(len(old['stones']),bool)]]; LV=[]; tri=0; by=0; u,P,t,r=axis(); kd=cKDTree(P[:,:2]); so=u[kd.query(old['stones'][:,:2])[1]]; k=(so>CUT[0])&(so<=CUT[1]); ST=[old['stones'][k]]
    ok=old['dep']>.02; kz=cKDTree(np.c_[old['x'],old['y']][ok]); LV=[old['z'][ok][kz.query(ST[0][:,:2])[1]]]
    for tag in PARTS:
        o=raster(tag)
        if tag=='up': row=int(np.argmin(np.abs(o['s'][:,70]-CUT[0]))); o=join(o,None,row,26.,old,False); rows=(o['s'][:,70]>PARTS[tag][0]-14)&(np.arange(len(o['s']))<=row)
        else:
            row=int(np.argmin(np.abs(o['s'][:,70]-CUT[1]))); o=join(o,None,row,26.,old,True); rows=(np.arange(len(o['s']))>=row)&(o['s'][:,70]<6291); e=ss(6256,6286,o['s']); o['z']=o['z']*(1-e)-.03*e; o['foam']=o['foam']*(1-ss(6262,6284,o['s'])); o['lake']=ss(6238,6280,o['s']); o['spd']=o['spd']*(1-.8*ss(6262,6286,o['s']))
        n,m=o['z'].shape; hx,hy=np.gradient(o['X'],axis=0),np.gradient(o['Y'],axis=0); wx,wy=np.gradient(o['X'],axis=1),np.gradient(o['Y'],axis=1); zs=gaussian_filter(o['z'],.7); a_=np.stack([hx,hy,np.gradient(zs,axis=0)],-1); b_=np.stack([wx,wy,np.gradient(zs,axis=1)],-1); no=np.cross(b_,a_); no*=np.sign(no[...,2:]+1e-12); no/=np.linalg.norm(no,axis=-1,keepdims=True); on=cv2.dilate((o['h']>-.02).astype(np.uint8),np.ones((5,5),np.uint8))>0; on&=rows[:,None]; q=on[:-1,:-1]&on[1:,:-1]&on[1:,1:]&on[:-1,1:]; ii=np.arange(n*m).reshape(n,m); vv=np.stack([o['X'],o['Y'],o['z']],-1); C=np.stack([o[k] for k in LAY],-1)
        first=np.flatnonzero(rows)[0]; last=np.flatnonzero(rows)[-1]; K=int(round((last-first)*.1/48)); cu=np.linspace(first,last,K+1).astype(int)
        for k in range(K):
            i0,i1=cu[k],cu[k+1]+1; Q=q[i0:i1-1]; I_=np.arange((i1-i0)*m).reshape(i1-i0,m); a,b,c,d=I_[:-1,:-1],I_[1:,:-1],I_[1:,1:],I_[:-1,1:]; z=o['z'][i0:i1]; e=np.abs(z[:-1,:-1]-z[1:,1:])<=np.abs(z[:-1,1:]-z[1:,:-1]); f=np.concatenate([np.stack([a,b,c],-1)[e&Q],np.stack([a,c,d],-1)[e&Q],np.stack([a,b,d],-1)[~e&Q],np.stack([b,c,d],-1)[~e&Q]]); us=np.unique(f); mp=np.zeros((i1-i0)*m,np.int64); mp[us]=np.arange(len(us)); f=mp[f]; v=vv[i0:i1].reshape(-1,3)[us]
            if np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])[:,2].mean()<0: f=f[:,::-1]
            x=surface('%s_%03d'%(tag,k),v,no[i0:i1].reshape(-1,3)[us],C[i0:i1].reshape(-1,len(LAY))[us],f,IX,OUT,MO); tri+=x[0]; by+=x[1]
        qz=np.load(V+'creek_%s.npz'%tag); st=qz['stones']; ss_=u[kd.query(st[:,:2])[1]]; st=st[(ss_<=CUT[0]) if tag=='up' else (ss_>CUT[1])]; F_=(o['X'],o['Y'],o['z'],o['h']); wetp=o['h']>.04; kw=cKDTree(np.c_[o['X'][wetp],o['Y'][wetp]]); lw=o['z'][wetp]; ST.append(st); LV.append(lw[kw.query(st[:,:2])[1]])
        L=qz['s'][-1]-qz['s'][0]; nb=int(L*4.6); i=g.integers(0,len(qz['s']),nb); j=np.clip(((g.choice([-1,1],nb)*(HALF*.40+np.abs(g.normal(0,HALF*.30,nb)))+HALF)/DXS).astype(int),0,len(WS)-1); rr=np.exp(g.normal(-1.75,.60,nb)).clip(.06,.75); zz=np.maximum(qz['B'],qz['Z']); gz=np.hypot(np.gradient(gaussian_filter(zz,1.),DXS,axis=0),np.gradient(gaussian_filter(zz,1.),DXS,axis=1)); ok=(gz[i,j]<.95)&(qz['E'][i,j]>.4+rr)&((qz['s'][i]<=CUT[0]) if tag=='up' else (qz['s'][i]>CUT[1]))&(qz['s'][i]<6285); i,j,rr=i[ok],j[ok],rr[ok]; nb=len(i); p=np.c_[qz['X'][i,j]+g.uniform(-.1,.1,nb),qz['Y'][i,j]+g.uniform(-.1,.1,nb)]; ST.append(np.c_[p,np.maximum(qz['B'][i,j],qz['Z'][i,j])-rr*.28,g.integers(0,18,nb),rr/1.05,g.uniform(0,6.283,nb),g.normal(0,.25,nb),g.normal(0,.25,nb)]); d,k=kw.query(p); LV.append(np.where(d<2.5,lw[k],-1e3))
        print(tag,'pieces',K,'triangles so far',tri,'MB',round(by/1e6,1),round(time.time()-t0),'s',flush=True)
    # far up the valley, where nobody gets near: a plain ribbon
    k=(u<=PARTS['up'][0]-10); s_=u[k][::8]; c=P[k][::8]; r_=r[k][::8]; w_=np.linspace(-5,5,11); X=c[:,0][:,None]+r_[:,0][:,None]*w_; Y=c[:,1][:,None]+r_[:,1][:,None]*w_; Z=c[:,2][:,None]+.10+fbm(X,Y,scale=2.,oct=3,seed=77)*.12; n,m=X.shape; v=np.stack([X,Y,Z],-1).reshape(-1,3); I_=np.arange(n*m).reshape(n,m); f=np.concatenate([np.stack([I_[:-1,:-1],I_[1:,:-1],I_[1:,1:]],-1).reshape(-1,3),np.stack([I_[:-1,:-1],I_[1:,1:],I_[:-1,1:]],-1).reshape(-1,3)])
    if np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])[:,2].mean()<0: f=f[:,::-1]
    C=np.stack([np.repeat(s_,m),np.tile(w_*1.1,n),np.clip(.42+fbm(X,Y,scale=7.,oct=3,seed=78)*.9,.05,.9).ravel(),np.full(n*m,.4),np.full(n*m,2.2),np.zeros(n*m)],-1); no=np.tile([0.,0,1.],(n*m,1))
    for k in range(5): a=n*k//5; b=min(n*(k+1)//5+1,n); q=(f>=a*m).all(1)&(f<b*m).all(1); x=surface('top_%d'%k,v[a*m:b*m],no[a*m:b*m],C[a*m:b*m],f[q]-a*m,IX,OUT,MO); tri+=x[0]; by+=x[1]
    # the old part
    q=old; f=calm(q); cs=q['s'][f].mean(1); f=f[(cs>CUT[0]-.12)&(cs<CUT[1]+.12)]; f=np.concatenate([f[:,[0,1,2]],f[:,[0,2,3]]]); v=np.stack([q['x'],q['y'],q['z']],-1); fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); 
    if fn[:,2].mean()<0: f=f[:,::-1]; fn=-fn
    v,fo=shore(v,f,(q['s']<CUT[0]+.4)|(q['s']>CUT[1]-.4)); q['foam']=np.maximum(q['foam'],.92*fo); fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    no=np.zeros_like(v); [np.add.at(no,f[:,k],fn) for k in range(3)]; no/=np.linalg.norm(no,axis=1,keepdims=True)+1e-12; C=np.stack([q[k] for k in LAY],-1); cs=q['s'][f].mean(1); K=6; cu=np.linspace(CUT[0]-.2,CUT[1]+.2,K+1)
    for k in range(K): ff=f[(cs>=cu[k])&(cs<cu[k+1])]; us=np.unique(ff); mp=np.zeros(len(v),np.int64); mp[us]=np.arange(len(us)); x=surface('film_%d'%k,v[us],no[us],C[us],mp[ff],IX,OUT,MO); tri+=x[0]; by+=x[1]
    json.dump(IX,open(OUT+'index.json','w')); ST=np.concatenate(ST); LV=np.concatenate(LV); names=['plants_namaqualand_boulder_0%d_LOD1'%k for k in range(2,7)]+['plants_rock_moss_set_01_rock0%d'%k for k in range(1,7)]+['plants_rock_moss_set_02_rock%02d'%k for k in range(7,14)]; M=turn(ST); PLC={n:M[ST[:,3].astype(int)==k].astype(np.float32) for k,n in enumerate(names)}; os.environ.get('STONES')=='keep' or (np.savez(PL+'stream.npz',**PLC),np.savez(PL+'stream_level.npz',**{n:LV[ST[:,3].astype(int)==k].astype(np.float32) for k,n in enumerate(names)}));      # STONES=keep: only the water anew, the stones as settle.py has laid them
    print('water pieces',len(IX),'triangles',tri,'MB',round(by/1e6,1),'stones',len(ST),round(time.time()-t0),'s')
def level():
    """how high the water stands, for the wet stones along it: added to the map of the bed"""
    q=dict(np.load(V+'creek_bed.npz')); H=q['H']; x0,y0,st=float(q['x0']),float(q['y0']),.5; n=np.zeros(H.shape); z=np.zeros(H.shape); P=[]
    for tag in PARTS: c=np.load(V+'creek_%s.npz'%tag); h=c['w']-c['B']; m=h>.05; m&=((c['s']<=CUT[0]) if tag=='up' else (c['s']>CUT[1]))[:,None]; P.append(np.stack([c['X'][m],c['Y'][m],c['w'][m]],-1))
    o=film(); m=(o['dep']>.03)&(o['s']>CUT[0])&(o['s']<CUT[1]); P.append(np.stack([o['x'][m],o['y'][m],o['z'][m]],-1)); P=np.concatenate(P); i=np.floor((P[:,1]-y0)/st+.5).astype(int); j=np.floor((P[:,0]-x0)/st+.5).astype(int); ok=(i>=0)&(j>=0)&(i<H.shape[0])&(j<H.shape[1]); np.add.at(n,(i[ok],j[ok]),1); np.add.at(z,(i[ok],j[ok]),P[ok,2]); from scipy.ndimage import distance_transform_edt; wet=n>0; d,ix=distance_transform_edt(~wet,return_indices=True); L=(z/np.maximum(n,1))[tuple(ix)]; g=gaussian_filter(np.where(wet,L,0),1.)/np.maximum(gaussian_filter(wet.astype(float),1.),1e-3); L=np.where(wet,g,L); L=np.where(d*st<4.,L,-1e4); q['L']=L.astype(np.float32); np.savez_compressed(V+'creek_bed.npz',**q); print('water level known in',int((L>-1e3).sum()),'cells')
if __name__=='__main__': dict(bed=bed,sim=sim,mesh=mesh,level=level)[sys.argv[1]]()
