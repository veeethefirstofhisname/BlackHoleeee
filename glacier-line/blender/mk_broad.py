"""broad leaved trees grown branch by branch (space colonisation), every leaf its own small folded blade -> geo/broad.npz"""
import numpy as np,time; from scipy.spatial import cKDTree
G=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/geo/'
def grow(seed,H,base,rx,rz,cz,na=2600,D=.20,di=3.2,dk=.42,lump=.22,trunk=(.02,.02),drop=0.):
    g=np.random.default_rng(seed); nb=int(9+lump*22); c=[]                              # the crown is a heap of leafy clouds, not one ball
    while len(c)<nb:
        q=g.uniform(-1,1,3); r_=np.linalg.norm(q)
        if .38<r_<.80 and q[2]>-.62 and all(np.linalg.norm(q-o_)>.34 for o_ in c): c.append(q)
        elif g.random()<.002: c.append(q*.5)
    c=np.array(c+[np.zeros(3)]); rb=np.r_[g.uniform(.27,.46,nb)*(1.08-.35*np.abs(c[:-1,2])),.42]; p=np.zeros((0,3))
    while len(p)<na:
        k_=g.choice(len(c),na,p=rb**3/(rb**3).sum()); d_=g.normal(0,1,(na,3)); d_/=np.linalg.norm(d_,axis=1,keepdims=True); q=c[k_]+d_*(rb[k_]*g.random(na)**.42)[:,None]*[1,1,.82]; p=np.vstack([p,q])[:na]
    A=p*[rx,rx,rz]+[0,0,cz]; bend=g.normal(0,.10,2); nz=np.arange(0,base,D); X=[np.array([bend[0]*np.sin(z*.8),bend[1]*np.sin(z*.7),z]) for z in nz]; P=[-1]+list(range(len(X)-1)); X=np.array(X); P=np.array(P); al=np.ones(len(A),bool); tries=0
    while al.any() and tries<230:
        tries+=1; T=cKDTree(X); d,i=T.query(A[al],distance_upper_bound=di if tries>6 else 30.); ok=np.isfinite(d); 
        if not ok.any(): break
        dv=A[al][ok]-X[i[ok]]; dv/=np.linalg.norm(dv,axis=1,keepdims=True); S=np.zeros((len(X),3)); np.add.at(S,i[ok],dv); n=np.nonzero(np.abs(S).sum(1)>0)[0]; v=S[n]; v/=np.linalg.norm(v,axis=1,keepdims=True)+1e-9; par=P[n]; pv=np.where((par>=0)[:,None],X[n]-X[np.maximum(par,0)],[0,0,1.]); pv/=np.linalg.norm(pv,axis=1,keepdims=True)+1e-9; v=v+pv*.55+g.normal(0,.16,v.shape)+np.array([0,0,.05-drop]); v/=np.linalg.norm(v,axis=1,keepdims=True); new=X[n]+v*D
        dd,_=T.query(new); k=dd>D*.45; 
        if not k.any(): break
        X=np.vstack([X,new[k]]); P=np.r_[P,n[k]]; dk_,_=cKDTree(X[-k.sum():]).query(A,distance_upper_bound=dk); al&=~np.isfinite(dk_)
    n=len(X); ch=np.zeros(n,int); np.add.at(ch,P[1:],1); r=np.zeros(n); e=1.96; acc=np.zeros(n)
    for i in range(n-1,-1,-1):
        r[i]=.0040 if ch[i]==0 else acc[i]**(1/e)
        if P[i]>=0: acc[P[i]]+=r[i]**e
    # sideways twigs so that the crown closes
    return X,P,r,ch,g
def tree(seed,H,leaf,nl,**kw):
    X,P,r,ch,g=grow(seed,H,**kw); n=len(X); V=[];F=[];nv=0; best=np.full(n,-1); 
    for i in range(1,n):
        p=P[i]
        if best[p]<0 or r[i]>r[best[p]]: best[p]=i
    start=[0]+[i for i in range(1,n) if best[P[i]]!=i]; sm=X.copy()
    for _ in range(2): q=sm.copy(); m=best>=0; q[1:]=np.where(m[1:,None],.5*sm[1:]+.25*(sm[P[1:]]+sm[np.maximum(best[1:],0)]),sm[1:]); q[0]=sm[0]; sm=q
    for s in start:
        c=[s] if s==0 else [P[s],s]
        while best[c[-1]]>=0: c.append(best[c[-1]])
        pts=sm[c]; rr=r[c].copy()
        if s>0: rr[0]=min(rr[0],rr[1]*1.25)
        else: h=pts[:,2]; rr=rr*(1+.75*np.exp(-h/.35))
        if len(pts)<2: continue
        k=9 if rr[0]>.05 else 6 if rr[0]>.018 else 4; t=np.gradient(pts,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True)+1e-9; u=np.cross(t,[.31,.87,.38]); u/=np.linalg.norm(u,axis=1,keepdims=True)+1e-9; w=np.cross(t,u); a=np.arange(k)*2*np.pi/k; ring=pts[:,None]+(np.cos(a)[None,:,None]*u[:,None]+np.sin(a)[None,:,None]*w[:,None])*rr[:,None,None]; V.append(ring.reshape(-1,3)); i=np.arange((len(pts)-1)*k); y,x=divmod(i,k); F.append(np.stack([y*k+x,y*k+(x+1)%k,(y+1)*k+(x+1)%k,(y+1)*k+x],1)+nv); nv+=len(pts)*k
    tw=np.nonzero(r<.0135)[0]; pr=(1/(r[tw]+.003)); j=g.choice(tw,nl,p=pr/pr.sum()); t=X[j]-X[np.maximum(P[j],0)]; t/=np.linalg.norm(t,axis=1,keepdims=True)+1e-9; c=X[j]-t*g.uniform(0,.2,nl)[:,None]; out=c-np.array([0,0,c[:,2].mean()]); out/=np.linalg.norm(out,axis=1,keepdims=True)+1e-9; d=t*.7+g.normal(0,.75,(nl,3))+out*.45+[0,0,-.18]; d/=np.linalg.norm(d,axis=1,keepdims=True); up=np.array([0,0,1.])+out*.55+g.normal(0,.42,(nl,3)); sd=np.cross(d,up); sd/=np.linalg.norm(sd,axis=1,keepdims=True)+1e-9; no=np.cross(sd,d); L=leaf*g.uniform(.65,1.25,nl); b=c+d*(leaf*g.uniform(.15,1.2,nl))[:,None]; W=L*.62; q=lambda s,l,h:b+d*(L*l)[:,None]+sd*(W*s)[:,None]+no*(L*h)[:,None]
    lv=np.stack([q(0,0,0),q(.42,.30,.10),q(.40,.62,.08),q(0,1.,-.10),q(-.40,.62,.08),q(-.42,.30,.10)],1).reshape(-1,3); k=np.arange(nl)[:,None]*6; lf=np.concatenate([k+[0,1,2,3],k+[3,4,5,0]]); dep=np.clip(np.linalg.norm((c-[0,0,c[:,2].mean()])/np.maximum(np.abs(c-[0,0,c[:,2].mean()]).max(0),.1),axis=1),0,1); av=np.repeat(np.clip(.25+.5*g.random(nl)+.35*(dep-.6)+.12*np.sin(c[:,0]*2.1+c[:,1]*1.7),0,1),6); return dict(bv=np.concatenate(V).astype(np.float32),bf=np.concatenate(F).astype(np.int32),lv=lv.astype(np.float32),lf=lf.astype(np.int32),la=av.astype(np.float32),r0=r[0],n=n)
if __name__=='__main__':
    t0=time.time(); out={}
    S=dict(lime=dict(seed=3,H=11.5,leaf=.092,nl=120000,base=1.9,rx=3.7,rz=4.9,cz=6.6,na=9500,D=.135,dk=.31,lump=.42,drop=.05),maple=dict(seed=8,H=9.,leaf=.105,nl=95000,base=1.7,rx=3.8,rz=3.5,cz=5.3,na=8200,D=.135,dk=.31,lump=.36,drop=.05),apple=dict(seed=15,H=5.2,leaf=.066,nl=60000,base=1.2,rx=2.6,rz=1.8,cz=2.95,na=5200,D=.11,dk=.25,lump=.20,drop=.10),pear=dict(seed=21,H=7.4,leaf=.070,nl=62000,base=1.4,rx=2.0,rz=2.95,cz=4.35,na=5600,D=.12,dk=.27,lump=.30,drop=.03),young=dict(seed=27,H=4.4,leaf=.074,nl=26000,base=1.3,rx=1.25,rz=1.6,cz=2.85,na=2600,D=.10,dk=.23,lump=.28,drop=.03))
    for n,k in S.items():
        T=tree(**k); print(n,'nodes',T['n'],'trunk radius',round(float(T['r0']),3),'branches',len(T['bv']),'leaves',len(T['lf'])//2,'height',T['lv'][:,2].max().round(1),'width',np.ptp(T['lv'][:,0]).round(1),round(time.time()-t0,1)); out.update({f'{n}_{q}':v for q,v in T.items() if q not in('n','r0')})
    np.savez(G+'broad.npz',**out)
