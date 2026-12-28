"""asphalt as its own thin layer on the ground, and the lists of all wall pieces, copings and low walls beside roads and railway
roads.py asphalt | walls | all"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); from model import *; import json,os; from ground import runs,clean; from scipy.ndimage import uniform_filter1d
PK=W0+'b3d/game/pkg/'; PL=W0+'b3d/game/place/'; os.makedirs(PL,exist_ok=True)
def height():
    """height of the finished ground (tiles) at any place"""
    from scipy.interpolate import LinearNDInterpolator as LI
    I=json.load(open(PK+'land/index.json')); C={}
    def f(x,y):
        x,y=np.atleast_1d(np.asarray(x,float)),np.atleast_1d(np.asarray(y,float)); z=np.full(x.shape,np.nan); todo=np.ones(x.shape,bool)
        for nm,(a,b,s,*_) in I.items():
            m=todo&(x>=a)&(x<=a+s)&(y>=b)&(y<=b+s)
            if not m.any(): continue
            if nm not in C: C[nm]=mesh_of('land/'+nm)
            z[m]=down(C[nm],x[m],y[m]); todo&=~m
            if not todo.any(): break
        return z
    return f
def mesh_of(nm):
    """the triangles of a piece, sorted into squares of 2 m for quick looking up"""
    H,v,n,c,f=glm.read(PK+nm+'.glm'); v=v.astype(np.float64)+np.array(H['at']); t=v[f]; lo=t[:,:,:2].min(1); hi=t[:,:,:2].max(1); return t,lo,hi
def down(M,x,y):
    """highest triangle under every point"""
    t,lo,hi=M; g=4.; x0,y0=lo.min(0); nx=int((hi[:,0].max()-x0)/g)+1; ny=int((hi[:,1].max()-y0)/g)+1; a=((lo-[x0,y0])/g).astype(int); b=((hi-[x0,y0])/g).astype(int); K,T=[],[]
    for dx in range(int((b-a)[:,0].max())+1):
        for dy in range(int((b-a)[:,1].max())+1): m=(a[:,0]+dx<=b[:,0])&(a[:,1]+dy<=b[:,1]); K.append((a[m,0]+dx)*ny+a[m,1]+dy); T.append(np.flatnonzero(m))
    K,T=np.concatenate(K),np.concatenate(T); o=np.argsort(K,kind='stable'); K,T=K[o],T[o]; k=((x-x0)/g).astype(int)*ny+((y-y0)/g).astype(int); s,e=np.searchsorted(K,k),np.searchsorted(K,k,'right'); z=np.full(len(x),np.nan); n=e-s; p=np.repeat(np.arange(len(x)),n); q=T[np.repeat(s-np.r_[0,np.cumsum(n)[:-1]],n)+np.arange(n.sum())]
    A,B,C=t[q,0],t[q,1],t[q,2]; px,py=x[p],y[p]; d=(B[:,1]-C[:,1])*(A[:,0]-C[:,0])+(C[:,0]-B[:,0])*(A[:,1]-C[:,1]); flat=np.abs(d)<1e-7; d=np.where(flat,1.,d); u=((B[:,1]-C[:,1])*(px-C[:,0])+(C[:,0]-B[:,0])*(py-C[:,1]))/d; w=((C[:,1]-A[:,1])*(px-C[:,0])+(A[:,0]-C[:,0])*(py-C[:,1]))/d; m=(u>-1e-6)&(w>-1e-6)&(u+w<1+1e-6)&~flat; zz=u*A[:,2]+w*B[:,2]+(1-u-w)*C[:,2]; np.fmax.at(z,p[m],zz[m]); return z
def asphalt(G):
    """for every road strips of 60 m; across: metres from the middle, along: metres from the start"""
    os.makedirs(PK+'road',exist_ok=True); IDX={}; Hh=height()
    for nm in('gorge','east','west','hill','station','quay','corner'):
        l=G.net.ways[nm]; n=len(l.s); R=l.right(); hs=l.dip; wet=np.zeros(n); d,_=G.net.kb.query(l.P[:,:2]); wet=1-ss(5,16,d)
        U=np.array([-1.,-.985,-.93,-.80,-.62,-.44,-.24,-.08,.08,.24,.44,.62,.80,.93,.985,1.]); e=np.stack([fbm(l.s,np.full(n,7.*k),scale=1.7,oct=4,seed=700+k)*.16+fbm(l.s,np.full(n,9.*k),scale=7.,oct=2,seed=705+k)*.16 for k in(0,1)])*l.calm; ln=l.lane; into=getattr(l,'into',None)
        step=2 if nm in('east','west') else 1; idx=np.arange(int(np.searchsorted(l.s,l.start-.01)),n,step); idx=np.r_[idx,n-1] if idx[-1]!=n-1 else idx; cut=int(60/(l.h*step))
        for a in range(0,len(idx)-1,cut):
            i=idx[a:a+cut+1]
            if len(i)<2: continue
            w=ln[i][:,None]; W=w+np.where(U[None]>0,l.ext[0,i][:,None],l.ext[1,i][:,None]); u=U[None]*W; u=u+np.where(np.abs(U)[None]>.9,np.where(U[None]>0,e[1][i][:,None],e[0][i][:,None])*((np.abs(U)[None]-.9)/.1),0); x=l.P[i,0][:,None]+R[i,0][:,None]*u; y=l.P[i,1][:,None]+R[i,1][:,None]*u; s=np.repeat(l.s[i][:,None],len(U),1)
            hq=np.broadcast_to(hs[i][:,None],x.shape)*(1 if into is None else ss(-.28,-.04,into.rim(x.ravel(),y.ravel(),.55).reshape(x.shape))); z=l.melt(x.ravel(),y.ravel(),(l.P[i,2][:,None]+l.cs[i][:,None]*u).ravel()).reshape(x.shape)+(.050+.024*np.maximum(w-np.abs(u),0)*(1-l.mouth[i][:,None]))*hq-.05*(1-hq)+fbm(x,y,scale=2.6,oct=3,seed=720)*.012; gz=Hh(x.ravel(),y.ravel()).reshape(x.shape); z=np.where(np.isfinite(gz),np.maximum(z,gz+(.035-.07*(1-hq))),z); ed=np.clip((np.abs(U)[None]-.80)/.2,0,1)*np.ones_like(u); dust=np.clip(.25+fbm(x,y,scale=14.,oct=3,seed=721)*1.1,0,1); V_=np.stack([x,y,z],-1); m,k=u.shape
            q=np.arange(m*k).reshape(m,k); f=np.concatenate([np.stack([q[:-1,:-1],q[:-1,1:],q[1:,1:]],-1).reshape(-1,3),np.stack([q[:-1,:-1],q[1:,1:],q[1:,:-1]],-1).reshape(-1,3)]); v=V_.reshape(-1,3); L=np.zeros((m*k,8),np.float32); L[:,0]=u.ravel(); L[:,1]=s.ravel(); L[:,5]=dust.ravel()*.6; L[:,6]=ed.ravel(); L[:,7]=np.repeat(wet[i],k)
            g1,g2=np.gradient(V_,axis=1),np.gradient(V_,axis=0); no=np.cross(g1,g2); no/=np.linalg.norm(no,axis=-1,keepdims=True); no=no.reshape(-1,3)
            if no[:,2].mean()<0: no=-no; f=f[:,::-1]
            # rims go down into the ground, and where the ground beside the road lies lower than that a shoulder of earth goes on (not on bridges), so that nobody looks under the asphalt
            for c in(0,k-1):
                b=len(v); w_=v[q[:,c]].copy(); w_[:,2]-=.16; w_[:,:2]+=(R[i]*(.05 if c else -.05)); v=np.concatenate([v,w_]); no=np.concatenate([no,no[q[:,c]]]); L=np.concatenate([L,L[q[:,c]]]); j=np.arange(m-1); t=np.concatenate([np.stack([q[j,c],q[j+1,c],b+j+1],-1),np.stack([q[j,c],b+j+1,b+j],-1)]); f=np.concatenate([f,t[:,::-1] if c else t])
                d=len(v); e_=w_.copy(); rough=fbm(l.s[i],np.full(m,11.*c),scale=1.3,oct=3,seed=731); e_[:,2]-=.66+.10*rough; e_[:,:2]+=R[i]*(1. if c else -1.)*(.24+.07*rough)[:,None]; out=np.c_[R[i][:,:2]*(1. if c else -1.),np.full(m,.38)]; out/=np.linalg.norm(out,axis=1,keepdims=True); l_=L[q[:,c]].copy(); l_[:,6]=1.; l_[:,5]=1.; v=np.concatenate([v,w_,e_]); no=np.concatenate([no,out,out]); L=np.concatenate([L,l_,l_]); far=np.flatnonzero(~(l.bridge[i][:-1]|l.bridge[i][1:])); p_,r_=d+far,d+m+far
                t=np.concatenate([np.stack([p_,p_+1,r_+1],-1),np.stack([p_,r_+1,r_],-1)]); f=np.concatenate([f,t[:,::-1] if c else t])
            at=np.round(v.mean(0)); name='road_%s_%03d'%(nm,a//cut); by=glm.write(PK+'road/'+name+'.glm',(v-at).astype(np.float32),no.astype(np.float32),L,f.astype(np.uint32),[['road',0,len(f)]],step=.001,cstep=[1/512.,1/64.]+[1/255.]*6,name=name,lib='game',kind='solid',at=at.tolist()); IDX[name]=[*v.min(0)[:2].tolist(),*v.max(0)[:2].tolist(),len(f),by]
    json.dump(IDX,open(PK+'road/index.json','w')); print('asphalt: pieces',len(IDX),'triangles',sum(a[4] for a in IDX.values()),'%.1f MB'%(sum(a[5] for a in IDX.values())/1e6))
def frame(p,x,out,b):
    """matrix of a wall piece: x along the wall, y into the hill, leaning back by b"""
    x=x/np.linalg.norm(x); h=np.array([-out[0],-out[1],0.]); h-=x*(h@x); h/=np.linalg.norm(h); z=np.cross(x,h); z=z*np.sign(z[2]); c,s=np.cos(b),np.sin(b); y=h*c-z*s; z=h*s+z*c; return np.stack([x,y,z,p],1)
def walls(G):
    """stones below the road wherever the ground falls away steeply"""
    g=np.random.default_rng(12); W={}; Hh=height(); LEAN=np.arctan(.125); tot={}; add=lambda n,m:W.setdefault(n,[]).append(m)
    lines={**{k:G.net.ways[k] for k in G.net.ways},'rail':G.net.rail}; log={}
    for nm,l in lines.items():
        R=l.right(); kind=getattr(l,'kind','rail')
        for j,sg in((0,1.),(1,-1.)):
            m=l.wall[j].copy(); k=np.flatnonzero(m); q=l.P[k,:2]+R[k]*sg*(l.hw[k]+.42)[:,None]; m[k]&=~((l.ext[j][k]>.3)|np.any([o_.rim(*q.T)<.5 for o_ in G.net.ways.values() if o_ is not l and o_.kind!='path'],0))                  # never on another road
            for a,b in runs(m):
                if (b-a)*l.h<3: continue
                i=np.arange(a,b+1); o=R[i]*sg; off=l.hw[i]+.42; P=np.c_[l.P[i,:2]+o*off[:,None],l.P[i,2]]; q=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; T=q[-1]; n=max(int(round(T/2.)),1); L=T/n
                # how deep it goes down: where the wall meets the ground
                far=[Hh(*(l.P[i,:2]+o*(off+d)[:,None]).T) for d in(.55,1.1,1.7)]; far=np.nanmin(np.where(np.isfinite(far),far,1e9),0); low=l.P[i,2]-np.minimum(far,l.P[i,2]); at=lambda s,Q:np.array([np.interp(s,q,Q[:,k]) for k in range(Q.shape[1])]); D=np.minimum(low+.35,24.)
                for r in range(25):
                    any_=False
                    for k in range(-1 if r%2 else 0,n):
                        s0=k*L+(L/2 if r%2 else 0); s1=s0+L; c0,c1=max(s0,0),min(s1,T)
                        if c1-c0<.3: continue
                        m=(q>=c0-.3)&(q<=c1+.3); need=D[m].max() if m.any() else 0
                        if need<=r: continue
                        any_=True; oo=at((c0+c1)/2,o); oo/=np.linalg.norm(oo); dn=(r+1)*np.cos(LEAN); du=(r+1)*np.sin(LEAN); p0,p1=at(c0,P),at(c1,P); e0,e1=at(c0,o),at(c1,o); p0[:2]+=e0/np.linalg.norm(e0)*du; p1[:2]+=e1/np.linalg.norm(e1)*du; p0[2]-=dn; p1[2]-=dn
                        x=p1-p0
                        if sg>0: M=frame(p0,x,oo,LEAN)                               # seen from the valley the piece must run from left to right
                        else: M=frame(p1,-x,oo,LEAN)
                        if np.cross(M[:,0],M[:,1])[2]<0: M=frame(p1 if sg>0 else p0,-M[:,0],oo,LEAN)
                        M[:,0]*=np.linalg.norm(x)/2.; add('mod/wall_%d'%g.integers(6),M)
                    if not any_: break
                # on top: slabs, or a low wall with gaps where a car could fall down
                deep=uniform_filter1d(D,int(6/l.h)|1,mode='nearest'); s=0.; low_=kind=='road'
                while s<T-.4:
                    dd=np.interp(s+1.5,q,deep); big=low_ and dd>1.9 and s+3.<T; w=3. if big else 2.; e=min(s+w,T); oo=at((s+e)/2,o); oo/=np.linalg.norm(oo); p0,p1=at(s,P),at(e,P); x=p1-p0; flip=np.cross(x,np.r_[-oo,0])[2]<0; M=frame(p1 if flip else p0,-x if flip else x,oo,0.); M[:,0]*=np.linalg.norm(x)/w
                    if big: M[:,3]+=M[:,1]*.36; add('mod/parapet_%d'%g.integers(4),M); s=e+g.uniform(.55,.95)
                    else: M[:,3]+=M[:,1]*.02+M[:,2]*-.02; add('mod/coping_%d'%g.integers(3),M); s=e
                log[nm]=log.get(nm,0)+T
    for k,v in W.items(): W[k]=np.array(v,np.float32)
    np.savez(PL+'walls.npz',**{k.replace('/','__'):v for k,v in W.items()}); print('walls (m):',{k:round(v) for k,v in log.items()},'pieces',{k.split('/')[1]:len(v) for k,v in sorted(W.items())})
if __name__=='__main__':
    G=Ground(); w=sys.argv[1:] or ['all']; t=time.time()
    if w[0] in('asphalt','all'): asphalt(G); print(round(time.time()-t),'s')
    if w[0] in('walls','all'): walls(G); print(round(time.time()-t),'s')
