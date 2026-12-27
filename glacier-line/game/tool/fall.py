"""the waterfall beside the great bridge for the game: bands of water that follow the paths of the simulated drops. The texture runs along the TIME of the fall, so everything on it speeds up like real falling water.
fall.py            bands (pkg/water/fall.glm) and the places where spray rises (place/mist.npz)"""
import sys,os,json; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import numpy as np,glm; from scipy.cluster.vq import kmeans2; from scipy.ndimage import gaussian_filter1d
W0='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; PK=W0+'game/pkg/lake/'; PL=W0+'game/place/'; DT=.03
def opened(H,L,c=.16):
    """how much light reaches a place inside the falling water: 1 at the front, 0 deep behind other water"""
    P=H[np.arange(H.shape[1])[None]<L[:,None]]; a=P.min(0)-1.5; n=np.ceil((P.max(0)+1.5-a)/c).astype(int); D=np.zeros(n,np.float32); i=((P-a)/c).astype(int); np.add.at(D,tuple(i.T),1.); from scipy.ndimage import gaussian_filter,map_coordinates; D=gaussian_filter(D,.8); O=np.array([H[:,40,0].mean()-H[:,0,0].mean(),H[:,40,1].mean()-H[:,0,1].mean(),0]); O/=np.linalg.norm(O); s=np.percentile(D[D>.5],70); T=0; side=np.array([-O[1],O[0],0])
    X=np.stack(np.meshgrid(*[np.arange(k) for k in n],indexing='ij'),0).reshape(3,-1).astype(np.float32); X=X[:,D.ravel()>.02] if False else X
    for d,w in((O,.34),(O*.7+[0,0,.7],.26),(O*.75+side*.65,.2),(O*.75-side*.65,.2)): t=sum(map_coordinates(D,X+(d[:,None]*k).astype(np.float32),order=1,mode='constant') for k in(1.5,2.5,3.5,5,7)); T=T+w*np.exp(-t/s*.55)
    T=T.reshape(n); return lambda p:np.clip(map_coordinates(T,((p-a)/c).T,order=1,mode='nearest'),0,1)
def bands(K=210,M=5,st=2):
    """K bands, M points across, one row every st steps"""
    q=np.load(W0+'geo/fallpaths.npz'); H,L=q['H'].astype(float),q['L'].astype(int); n,T,_=H.shape; op=opened(H,L); ok=L>25; H,L=H[ok],L[ok]; n=len(H); g=np.random.default_rng(3); i=np.arange(n)
    F=np.concatenate([H[i,np.minimum(k,L-1)]*w for k,w in((0,2.2),(10,1.6),(25,1.2),(45,1.),(70,.8))],1); c,l=kmeans2(F,K,minit='++',seed=5,iter=25); V=[];N=[];C=[];Fc=[];nv=0; out=np.array([0,0,0.]); cen=H[:,20:60].mean((0,1)); O=np.array([H[:,40,0].mean()-H[:,0,0].mean(),H[:,40,1].mean()-H[:,0,1].mean(),0]); O/=np.linalg.norm(O); print('outwards',O.round(2),'steps',np.percentile(L,[5,50,95]))
    for k in range(K):
        a=np.flatnonzero(l==k)
        if len(a)<12: continue
        m=int(np.percentile(L[a],70)); P=H[a][:,:m]; w=(np.arange(m)[None]<L[a][:,None]).astype(float); w=np.maximum(w,1e-6); mid=(P*w[...,None]).sum(0)/w.sum(0)[:,None]; mid=gaussian_filter1d(mid,1.6,axis=0,mode='nearest'); d=P-mid; cov=np.einsum('ijk,ijl,ij->jkl',d[:,:,:2],d[:,:,:2],w)/w.sum(0)[:,None,None]; e,ve=np.linalg.eigh(cov); ax=ve[:,:,1]
        for j in range(1,m): ax[j]*=np.sign(ax[j]@ax[j-1]+1e-9)
        ax=gaussian_filter1d(ax,4,axis=0,mode='nearest'); ax/=np.linalg.norm(ax,axis=1,keepdims=True); s=gaussian_filter1d(np.sqrt(np.maximum(e[:,1],1e-5)),4,mode='nearest'); thick=gaussian_filter1d(np.sqrt(np.maximum(e[:,0],1e-6)),4,mode='nearest'); wd=np.clip(1.75*s,.05,1.4); v=np.linalg.norm(np.gradient(mid,axis=0),axis=1)/DT; r=np.arange(0,m,st); R=len(r); u=np.linspace(-1,1,M)
        bow=thick[r][:,None]*1.2*(1-u[None]**2)*g.choice([-1,1]); nrm=np.stack([-ax[r][:,1],ax[r][:,0]],-1); nrm*=np.sign((nrm@O[:2]).sum()); p=np.zeros((R,M,3)); p[...,:2]=mid[r][:,None,:2]+ax[r][:,None]*(u[None]*wd[r][:,None])[...,None]+nrm[:,None]*bow[...,None]; p[...,2]=mid[r][:,None,2]
        dens=np.clip(len(a)/(2*wd[r]*np.maximum(v[r],1.)*n)*420.,.0,1.); fade=np.clip((m-r)/6.,0,1); tu=np.gradient(p,axis=1); tv=np.gradient(p,axis=0); no=np.cross(tu,tv); no/=np.linalg.norm(no,axis=-1,keepdims=True)+1e-9; no*=np.sign(no@O)[...,None]; no=no*.6+O*.4+[0,0,.15]; no/=np.linalg.norm(no,axis=-1,keepdims=True)
        q_=np.zeros((R,M,8),np.float32); q_[...,0]=(u[None]*wd[r][:,None])+g.integers(0,40)*.37; q_[...,1]=(r*DT)[:,None]+g.uniform(0,1.7); q_[...,2]=(1-u[None]**2)**.8; q_[...,3]=fade[:,None]; q_[...,4]=dens[:,None]; q_[...,5]=np.minimum(v[r],20)[:,None]; q_[...,6]=(r*DT)[:,None]; q_[...,7]=op(p.reshape(-1,3)).reshape(R,M)
        I=np.arange(R*M).reshape(R,M)+nv; a_,b_,c_,d_=I[:-1,:-1].ravel(),I[1:,:-1].ravel(),I[1:,1:].ravel(),I[:-1,1:].ravel(); Fc.append(np.concatenate([np.stack([a_,b_,c_],-1),np.stack([a_,c_,d_],-1)])); V.append(p.reshape(-1,3)); N.append(no.reshape(-1,3)); C.append(q_.reshape(-1,8)); nv+=R*M
    V,N,C,Fc=map(np.concatenate,(V,N,C,Fc)); at=np.floor(V.min(0)); b=glm.write(PK+'fall.glm',(V-at).astype(np.float32),N.astype(np.float32),C.astype(np.float32),Fc,[['fall_game',0,len(Fc)]],step=.004,nbit=8,cstep=[1/256.,1/256.,1/64.,1/64.,1/64.,1/16.,1/128.,1/32.],name='fall',lib='water_game',kind='spray',at=at.tolist())
    IX=json.load(open(PK+'index.json')); IX['fall']=[*np.round([*V.min(0),*V.max(0)],1).tolist(),len(Fc),b]; json.dump(IX,open(PK+'index.json','w')); print('bands',len(np.unique(l)),'triangles',len(Fc),b,'bytes','density',np.percentile(C[:,4],[5,50,95]).round(2),'speed',np.percentile(C[:,5],[5,50,95]).round(1))
def mist(n=260):
    """where drops hit the rock hard, spray rises: place, strength, lifetime"""
    q=np.load(W0+'geo/fallpaths.npz'); H,h,L=q['H'],q['hits'],q['L']; k=(h>np.percentile(h[h>0],60)); k&=np.arange(h.shape[1])[None]<L[:,None]; P=H[k]; w=h[k]; e=H[np.arange(len(H)),np.maximum(L-1,0)]; P=np.concatenate([P,e]); w=np.concatenate([w,np.full(len(e),np.percentile(w,95))]); g=np.random.default_rng(8); i=g.choice(len(P),n,p=w/w.sum()); p=P[i]+g.normal(0,.15,(n,3)); s=np.where(p[:,2]<251,1.7,.80)*g.uniform(.7,1.3,n); M=np.zeros((n,3,4),np.float32); M[:,0,0]=M[:,1,1]=M[:,2,2]=s; M[:,:,3]=p; np.savez(PL+'mist.npz',lake__puff=M)
    K=4; v=[];u=[];f=[]
    for k in range(K):
        a=np.array([[0,0],[1,0],[1,1],[0,1]],float); e=(a-.5)*(1.6+.3*k); v.append(np.c_[e[:,0],np.full(4,.1*k),e[:,1]+.4]); u.append(np.c_[a,np.zeros((4,2)),np.full(4,k/K),np.full(4,[2.6,3.4,3.,4.][k]),np.full(4,[1.,.75,1.15,.6][k]),np.full(4,k)]); f+=[[4*k,4*k+1,4*k+2],[4*k,4*k+2,4*k+3]]
    v=np.concatenate(v).astype(np.float32); by=glm.write(PK+'puff.glm',v,np.tile(np.array([0,0,1.],np.float32),(len(v),1)),np.concatenate(u).astype(np.float32),np.array(f),[['mist_game',0,len(f)]],step=.002,nbit=8,cstep=[1/64.]*8,name='puff',lib='water_game',kind='spray'); IX=json.load(open(PK+'index.json')); IX['puff']=[*np.round([*v.min(0),*v.max(0)],1).tolist(),len(f),by]; json.dump(IX,open(PK+'index.json','w')); print('spray places',n,'height',np.percentile(p[:,2],[5,50,95]).round(1))
if __name__=='__main__': bands(); mist()
