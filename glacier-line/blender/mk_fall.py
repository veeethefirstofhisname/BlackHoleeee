"""the fall: water followed down the rock and drawn as short streaks, the way a camera sees it in a quarter of a second"""
from terrain import *; from scipy.spatial import cKDTree; import time,sys
from scipy.ndimage import gaussian_filter1d,gaussian_filter
g=np.random.default_rng(21); t0=time.time(); q=dict(np.load(G+'water.npz')); q0,O,sd=q['lip'][:3].astype(float),q['lip'][3:6].astype(float),q['lip'][6:9].astype(float)
NQ=np.load(G+'near.npz')['v']; X0,Y0=NQ[0,0,0],NQ[0,0,1]; gz=lambda x,y:map_coordinates(NQ[...,2],[(y-Y0)/.6,(x-X0)/.6],order=1,mode='nearest')
R=np.load(G+'rock.npz'); V,F=R['face_v'],R['face_f']; end=np.array([50.5,123.]); lo=np.array([38.,112.,244.]); hi=np.array([70.,138.,282.]); box=((V>lo)&(V<hi)).all(1); idx=np.nonzero(box)[0]; mp=np.full(len(V),-1); mp[idx]=np.arange(len(idx)); Fk=mp[F]; Fk=Fk[(Fk>=0).all(1)]; Vb=V[idx].astype(float)
fn=np.cross(Vb[Fk[:,1]]-Vb[Fk[:,0]],Vb[Fk[:,3]]-Vb[Fk[:,0]]); Nb=np.zeros_like(Vb); [np.add.at(Nb,Fk[:,j],fn) for j in range(4)]; Nb/=np.linalg.norm(Nb,axis=1,keepdims=True)+1e-9; T=cKDTree(Vb); print('rock points',len(Vb),'spacing',np.median(T.query(Vb[::50],k=2)[0][:,1]).round(3))
VX=.12; dims=np.ceil((hi-lo)/VX).astype(int)
def smooth3(s,seed,sc):                                                               # still noise in space, so neighbouring drops share the same bends
    n_=np.ceil((hi-lo)/sc).astype(int)+3; f=np.random.default_rng(seed).normal(0,1,n_); return lambda p:map_coordinates(f,((p-lo)/sc).T,order=1,mode='nearest')
WX,WY=smooth3(1,5,.55),smooth3(1,6,.55); WX2,WY2=smooth3(1,7,1.7),smooth3(1,8,1.7)
def start(n):
    th=g.choice(4,n,p=[.52,.24,.15,.09]); off=np.array([-.10,.16,-.36,.42])[th]+g.normal(0,.07,n)
    p=q0[None]+O*(.45-1.5*g.random(n)**1.6)[:,None]+np.array([0,0,.10])+sd*off[:,None]+np.array([0,0,1.])*np.abs(g.normal(0,.06,n))[:,None]
    return p,O*g.normal(1.35,.16,n)[:,None]+sd*(np.array([-.15,.35,-.95,1.25])[th]+g.normal(0,.10,n))[:,None]
def run(n,pull=None,steps=300,dt=.03,c=0.):
    p,v=start(n); H=np.empty((steps+1,n,3),np.float32); H[0]=p; alive=np.ones(n,bool); L=np.full(n,steps); hits=np.zeros((steps+1,n),np.float32)
    for i in range(steps):
        a=np.zeros_like(p); a[:,2]=-9.81; sp=np.linalg.norm(v,axis=1,keepdims=True)+1e-6
        if pull is not None:
            gr=np.stack([map_coordinates(pull[k],((p-lo)/VX).T,order=1,mode='nearest') for k in range(3)],-1); vh=v/sp; gr-=vh*(gr*vh).sum(1,keepdims=True); a+=c*gr
        v+=a*dt; v*=1-.035*np.minimum(sp/6,2.); p=p+v*dt
        d,j=T.query(p,k=3,workers=-1); w=1/(d+.03); w/=w.sum(1,keepdims=True); r0=(Vb[j]*w[...,None]).sum(1); n0=(Nb[j]*w[...,None]).sum(1); n0/=np.linalg.norm(n0,axis=1,keepdims=True); h=((p-r0)*n0).sum(1); hit=(h<.05)&(d[:,0]<1.2); vn=np.minimum((v*n0).sum(1),0); hits[i+1]=np.where(hit,-vn,0)
        p[hit]+=n0[hit]*(.05-h[hit])[:,None]; v[hit]-=n0[hit]*(vn[hit]*(1.12+.30*g.random(hit.sum())))[:,None]; to=np.c_[end-p[:,:2],np.zeros(n)]; to/=np.linalg.norm(to,axis=1,keepdims=True)+1e-6; to-=n0*(to*n0).sum(1,keepdims=True)
        v[hit]=v[hit]*.962+to[hit]*2.6*dt+np.c_[WX(p[hit])+.7*WX2(p[hit]),WY(p[hit])+.7*WY2(p[hit]),np.zeros(hit.sum())]*3.2*dt+g.normal(0,.05,(hit.sum(),3))
        gl=gz(p[:,0],p[:,1])+.04; lowp=p[:,2]<gl; p[lowp,2]=gl[lowp]; hits[i+1]=np.where(lowp,np.maximum(hits[i+1],-v[:,2]),hits[i+1]); v[lowp,2]*=-.12; v[lowp]*=.90; done=alive&lowp&(np.hypot(*(p[:,:2]-end).T)<2.2); done|=alive&lowp&(np.linalg.norm(v,axis=1)<.6)&(i>60); L[done]=i+1; alive&=~done; H[i+1]=p
    return H.transpose(1,0,2),L,hits.T
def field(H,L,s=.20,wide=.75,rep=1.25):
    """pulls into ropes a hand wide, pushes the ropes apart"""
    k=np.arange(H.shape[1])[None]<L[:,None]; P=H[k]; D=np.histogramdd(P,bins=dims,range=list(zip(lo,hi)))[0].astype(np.float32); A=gaussian_filter(D,s/VX); B=gaussian_filter(D,wide/VX); g_=np.gradient(np.log(A+A.max()*2e-4)-rep*np.log(B+B.max()*2e-4),VX); return [np.clip(x,-9,9).astype(np.float32) for x in g_],A
pull=None; C_=float(sys.argv[2]) if len(sys.argv)>2 else .18
for it,(n,c,s) in enumerate(((5000,0,.20),(5000,.5*C_,.18),(6000,C_,.16))): H,L,_=run(n,pull,c=c); pull,D=field(H,L,s); print('round',it,'steps',np.percentile(L,[5,50,95]).round(),'end',H[np.arange(n),L-1].mean(0).round(1),round(time.time()-t0,1),flush=True)
N=int(sys.argv[1]) if len(sys.argv)>1 else 13000; H,L,hits=run(N,pull,c=C_); far=np.linalg.norm(H[np.arange(N),L-1]-np.r_[end,250.],axis=1); k_=far<9.; print('kept paths',k_.mean().round(3)); H,L,hits=H[k_],L[k_],hits[k_]; N=len(H); H=gaussian_filter1d(H,1.0,axis=1,mode='nearest').astype(np.float32); sp=np.linalg.norm(np.diff(H,axis=1),axis=2)/.03; print('speed',np.percentile(sp[np.arange(sp.shape[1])[None]<L[:,None]],[5,25,50,75,95]).round(1))
for z in range(276,250,-3): k=(np.abs(H[...,2]-z)<.2)&(np.arange(H.shape[1])[None]<L[:,None]); u=(H[k]-H[k].mean(0))@np.array([.64,-.77,0]) if k.any() else np.zeros(1); print('z',z,H[k].mean(0).round(1) if k.any() else '-','width 10-90 %',(np.percentile(u,90)-np.percentile(u,10)).round(2))
# streaks: pieces of the paths, as long as the water moves while the shutter is open
K=7; per=9; i=np.repeat(np.arange(N),per); D_=g.uniform(.05,.30,len(i))**1.; s0=g.random(len(i))*(L[i]-2); s1=np.minimum(s0+D_/.03,L[i]-1); ok=s1-s0>1.2; i,s0,s1=i[ok],s0[ok],s1[ok]; u=np.linspace(0,1,K)[None]; tt=s0[:,None]+(s1-s0)[:,None]*u; a=np.floor(tt).astype(int); f=(tt-a)[...,None]; P=H[i[:,None],a]*(1-f)+H[i[:,None],np.minimum(a+1,H.shape[1]-1)]*f
P+=g.normal(0,.030,(len(P),1,3)); r=g.uniform(.0040,.0105,len(P))*(1+1.6*(g.random(len(P))<.08))
def grain(seed,sx,sz):
    S_=np.array([sx,sx,sz]); f=np.random.default_rng(seed).normal(0,1,np.ceil((hi-lo)/S_).astype(int)+3); return lambda p:map_coordinates(f,((p-lo)/S_).T,order=2,mode='nearest')
m0=P[:,K//2].astype(float); w_=grain(31,.15,1.5)(m0)*.9+grain(32,.34,2.6)(m0)*1.0+grain(33,.8,1.1)(m0)*.55; w_=1/(1+np.exp(-1.9*(w_-.10))); keep=g.random(len(P))<.10+.90*w_; P,r,w_=P[keep],r[keep],w_[keep]                  # water comes in braids: thick white strands with dark rock between
rad=(r[:,None]*np.sin(np.pi*(.10+.82*u))**.8).astype(np.float32); al=np.clip(g.beta(1.6,3.0,len(P))*(.45+.75*w_),.04,.90).astype(np.float32)
# mist where the water strikes
jx=np.argwhere(hits>1.6); w=hits[jx[:,0],jx[:,1]]**1.5; m_=jx[g.choice(len(jx),16000,p=w/w.sum())]; mp_=H[m_[:,0],np.minimum(m_[:,1],H.shape[1]-1)]; mv=g.normal(0,.55,(len(mp_),3))+np.array([-.25,-.35,.50]); mt=g.uniform(0,.55,len(mp_)); mp_=mp_+mv*mt[:,None]+np.array([0,0,-4.9])*(mt**2)[:,None]*.6; e_=mv+np.array([0,0,-9.8])*mt[:,None]*.6; e_*=g.uniform(.02,.06,len(mp_))[:,None]; MP=(mp_[:,None]+e_[:,None]*np.linspace(-.5,.5,3)[None,:,None]).astype(np.float32); mr=g.uniform(.004,.010,len(MP)).astype(np.float32)
kk=np.linspace(0,1,80)[None]*(L[:4000,None]-1); a=np.floor(kk).astype(int); path=H[np.arange(4000)[:,None],a]
q.update(fall=path.astype(np.float32),streak=P.astype(np.float32),streak_r=rad,streak_a=al,mist=MP,mist_r=mr); np.savez(G+'water.npz',**q); print('streaks',P.shape,'mist',MP.shape,round(time.time()-t0,1))
