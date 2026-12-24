"""cloth for the walkers: what they wear hangs from the shoulders or the belt, falls into folds and swings while they walk.
Own solver (small steps, XPBD): threads that hardly stretch, that resist bending, weight, touch and friction on the old smooth garment, which stands for the body under it.
venv/bin/python py/folds.py geo/cloth/w3_xxx.npz shirt|trousers|sleeves [fine=1 wide=1.08 long=1.02 B=9e-6 rho=.18 steps=110 turns=3 time=1.09 settle=1.2 try=1]"""
import sys,time,numpy as np
from numba import njit
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
a=[q for q in sys.argv[1:] if '=' not in q]; kv=dict(q.split('=') for q in sys.argv[1:] if '=' in q); P,kind=a[:2]; R=dict(np.load(P)); num=lambda k,d:float(kv.get(k,d)); t00=time.time(); ss=lambda a,b,x:(lambda q:q*q*(3-2*q))(np.clip((x-a)/(b-a),0,1)); un=lambda q:q/np.maximum(np.linalg.norm(q,axis=-1,keepdims=True),1e-12)
def edges(t): e=np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1); E,inv=np.unique(e,axis=0,return_inverse=True); return E,inv.reshape(3,len(t))
def loop(n,t,corner):
    """one Loop subdivision: matrix from old to new points, new triangles, what hangs on the corners"""
    E,iv=edges(t); m=len(E); c=np.bincount(iv.ravel(),minlength=m); ins=c==2; opp=np.concatenate([t[:,2],t[:,0],t[:,1]]); rows,cols,val=[],[],[]
    def put(r,c_,v): rows.append(np.broadcast_to(r,c_.shape).ravel()); cols.append(c_.ravel()); val.append(np.broadcast_to(v,c_.shape).ravel().astype(float))
    k=np.arange(m); w=np.where(ins,.375,.5); put(n+k,E[:,0],w); put(n+k,E[:,1],w); q=ins[iv.ravel()]; put(n+iv.ravel()[q],opp[q],np.full(q.sum(),.125))
    rim=np.zeros(n,bool); rim[E[~ins].ravel()]=True; deg=np.bincount(E.ravel(),minlength=n); b=np.where(deg==3,3/16,3/(8*np.maximum(deg,1))); i=np.arange(n); put(i,i,np.where(rim,.75,1-deg*b))
    for x,y in((0,1),(1,0)): z=~rim[E[:,x]]; put(E[z,x],E[z,y],b[E[z,x]]); z=~ins; put(E[z,x],E[z,y],np.full(z.sum(),.125))
    S=coo_matrix((np.concatenate(val),(np.concatenate(rows),np.concatenate(cols))),shape=(n+m,n)).tocsr(); S=S.multiply(1/np.asarray(S.sum(1))).tocsr(); ab,bc,ca=n+iv; T=np.concatenate([np.stack(q,1) for q in((t[:,0],ab,ca),(t[:,1],bc,ab),(t[:,2],ca,bc),(ab,bc,ca))]); O={}
    for k_,u in corner.items(): A,B,C=u[:,0],u[:,1],u[:,2]; x,y,z=(A+B)/2,(B+C)/2,(C+A)/2; O[k_]=np.concatenate([np.stack(q,1) for q in((A,x,z),(B,y,x),(C,z,y),(x,y,z))])
    return S,T,O
v,t=R['v'].astype(float),R['t']; corner={k:R[k] for k in R if k=='uv' or k.startswith('co_')}; nb=len(R['bn']); W=np.zeros((len(v),nb)); [np.add.at(W,(np.arange(len(v)),R['i'][:,k]),R['w'][:,k]) for k in range(R['i'].shape[1])]; at={k:R[k].astype(float) for k in R if k.startswith('at_')}
# the thinning left points twice at seams of the picture: join them for the cloth, so that it does not come apart there
for _ in range(int(num('fine',1))):
    S,t,corner=loop(len(v),t,corner); v,W=S@v,S@W; at={k:S@q for k,q in at.items()}
n=len(v); I=np.argsort(-W,1)[:,:4]; Q=np.take_along_axis(W,I,1); Q/=Q.sum(1,keepdims=True); D=R['D'].astype(float); NP=len(D); hom=np.c_[v,np.ones(n)]
A_=np.stack([np.einsum('nk,nkij->nij',Q,D[p][I]) for p in range(NP)]); Y=np.einsum('pnij,nj->pni',A_,hom); print(kind,'points',n,'triangles',len(t),'set up',round(time.time()-t00,1),'s',flush=True)
def normals(y): f=np.cross(y[t[:,1]]-y[t[:,0]],y[t[:,2]]-y[t[:,0]]); N=np.zeros_like(y); [np.add.at(N,t[:,k],f) for k in range(3)]; return un(N)
N0=normals(v); E,iv=edges(t); lb=connected_components(coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),shape=(n,n)),directed=False)[1]; big=np.bincount(lb).argmax(); main=lb==big; s_=np.sign(np.sum(((v-np.array([0,0,0]))[:,:2]-v[main][:,:2].mean(0))*N0[:,:2],1)[main].mean()); print('pieces',np.sort(np.bincount(lb))[::-1][:6],'normals point out' if s_>0 else 'normals point in',flush=True); 
if kind=='trousers':                                                                       # over hollows the cloth lies like a skirt, it never follows every shape of the seat
    from scipy.sparse import coo_matrix as cm; e_=np.concatenate([E,E[:,::-1]]); M_=cm((np.ones(len(e_)),(e_[:,0],e_[:,1])),shape=(n,n)).tocsr(); dg=np.asarray(M_.sum(1)); top_=v[:,2].max(); z_=(ss(.0,.05,top_-v[:,2])*(1-ss(.15,.225,top_-v[:,2]))*ss(-.02,.03,(v[:,1]-v[:,1].mean())*num('back',1.)))[:,None]; b=v.copy()
    for _ in range(int(num('even',260))): q=M_@b/dg; o=np.maximum(((q-b)*N0*s_).sum(1,keepdims=True),0)*N0*s_; b=b+z_*(o+.18*(q-b-o))
    for _ in range(8): b=b+z_*.5*(M_@b/dg-b)
    print('seat evened out by up to mm',round(float(np.linalg.norm(b-v,axis=1).max()*1000),1),flush=True); hom=np.c_[b,np.ones(n)]; Y=np.einsum('pnij,nj->pni',A_,hom)
NY=np.stack([normals(Y[p])*s_ for p in range(NP)])
# pattern: how long every thread is when nothing pulls
bn=[str(q) for q in R['bn']]; arm={s:W[:,[i for i,b in enumerate(bn) if b.endswith('.'+s) and b.startswith(('upperarm','lowerarm','wrist','metacarpal','finger'))]].sum(1) for s in 'LR'}; armw=arm['L']+arm['R']; wide=num('wide',1.08) if kind!='trousers' else num('wide',1.06); long=num('long',1.02) if kind!='trousers' else num('long',1.03); up=v.copy(); th=np.radians(num('raise',34) if kind!='trousers' else 0)
for s,w in arm.items():
    z=(w>.35)&(w<.65)
    if z.sum()<5: continue
    c=v[z].mean(0); sg=np.sign(c[0]-v[main][:,0].mean()); r=np.array([[np.cos(th*sg),0,np.sin(th*sg)],[0,1,0],[-np.sin(th*sg),0,np.cos(th*sg)]]); r=r if (r@np.array([sg,0,0]))[2]>0 else r.T; up+=w[:,None]*((v-c)@r.T+c-v); print('sleeve',s,'joint',c.round(2),flush=True)
def lens(E): d=v[E[:,0]]-v[E[:,1]]; g=np.linalg.norm(d,axis=1); wd=wide+(num('sleeve',1.10)-wide)*np.clip(armw[E].mean(1),0,1) if kind!='trousers' else np.full(len(E),wide); s2=np.sqrt((d[:,:2]**2).sum(1)*wd**2+d[:,2]**2*long**2)/np.maximum(g,1e-9); return np.linalg.norm(up[E[:,0]]-up[E[:,1]],axis=1)*s2
L=np.maximum(lens(E),2e-4)
if kind=='trousers':                                                                       # close at the hips, wider down the leg; behind the knee the cloth is used to being bent
    dw=v[:,2].max()-v[:,2]; wz=np.interp(dw,[0,.10,.22,.45,.70,1.1],[1.,1.0,1.+.35*(wide-1),wide,1.+1.35*(wide-1),1.+1.5*(wide-1)])/wide; d=v[E[:,0]]-v[E[:,1]]; h2=(d[:,:2]**2).sum(1)/np.maximum((d**2).sum(1),1e-12); L*=1+(wz[E].mean(1)-1)*h2; lp=np.stack([np.linalg.norm(Y[p][E[:,0]]-Y[p][E[:,1]],axis=1) for p in range(NP)]); L*=np.clip(np.percentile(lp,num('used',30),axis=0)/np.maximum(np.linalg.norm(d,axis=1),1e-9),.80,1.03); print('threads used to bending: shortest factor',round(float(np.percentile(lp.min(0)/np.maximum(np.linalg.norm(d,axis=1),1e-9),1)),2),flush=True)
if kind=='shirt': bz=~main&(v[:,2]<v[main,2].min()+.05); L[bz[E].all(1)]*=.93                 # the band at the hem is a little tighter
la,lb_,lc=L[iv[1]],L[iv[2]],L[iv[0]]; cs=lambda x,y,z:np.clip((x*x+y*y-z*z)/(2*x*y),-.995,.995); cot=lambda c:c/np.sqrt(1-c*c); cA,cB,cC=cs(lb_,lc,la),cs(la,lc,lb_),cs(la,lb_,lc); ar=.5*lb_*lc*np.sqrt(1-cA*cA); ka,kb,kc=cot(cA),cot(cB),cot(cC)
m_=np.zeros(n); [np.add.at(m_,t[:,k],ar/3) for k in range(3)]; m_*=num('rho',.18 if kind=='shirt' else .24); m_=np.maximum(m_,np.median(m_)*.15); w_=1/m_
# hinges
side=np.concatenate([np.arange(len(t))]*3); eid=iv.ravel(); o_=np.argsort(eid,kind='stable'); c_=np.bincount(eid,minlength=len(E)); st=np.concatenate([[0],np.cumsum(c_)[:-1]]); q=np.flatnonzero(c_==2); f1,f2=side[o_[st[q]]],side[o_[st[q]+1]]; a_,b_=E[q,0],E[q,1]; CT=np.stack([ka,kb,kc],1); at_=lambda f,p:CT[f,(t[f]==p[:,None]).argmax(1)]; opp=lambda f:t[f].sum(1)-a_-b_
c1,c2,c3,c4=at_(f1,a_),at_(f2,a_),at_(f1,b_),at_(f2,b_); H=np.stack([a_,b_,opp(f1),opp(f2)],1).astype(np.int32); K=np.stack([c3+c4,c1+c2,-(c1+c3),-(c2+c4)],1); B=num('B',9e-6 if kind=='shirt' else 2.2e-5); ah=(ar[f1]+ar[f2])/(3*B); ok=(np.abs(K).max(1)<40); H,K,ah=H[ok],K[ok],ah[ok]
# small pieces (hem, buttons) hang on the big one
ex,el=[],[]
if (~main).any(): k=np.flatnonzero(~main); mk=np.flatnonzero(main); d,j=cKDTree(v[mk]).query(v[k],k=3); ex=np.stack([np.repeat(k,3),mk[j.ravel()]],1); el=np.maximum(d.ravel(),3e-4)
if (~main).any() and kind=='shirt':                                                          # the band at the hem is sewn on along its upper rim, without a gap
    rim=np.unique(E[c_==1]); mb=rim[main[rim]&(v[rim,2]<v[main,2].min()+.045)]; bd=np.flatnonzero(~main&(v[:,2]<v[main,2].min()+.05)); tb=bd[cKDTree(v[bd][:,:2]).query(v[bd][:,:2],k=9)[1]]; up_=bd[v[bd,2]>=v[tb,2].max(1)-.002]
    if len(mb)>30 and len(up_)>30: keep=~np.isin(ex[:,0],bd); ex,el=ex[keep],el[keep]; j=cKDTree(v[up_]).query(v[mb])[1]; k=cKDTree(v[mb]).query(v[up_])[1]; new=np.concatenate([np.stack([up_[j],mb],1),np.stack([up_,mb[k]],1)]); ex=np.concatenate([ex,new]); el=np.concatenate([el,np.full(len(new),2e-4)]); print('hem band',len(bd),'points sewn on with',len(new),'stitches',flush=True); BAND=bd; RIM=mb
z=-v[E].mean(1)[:,2]; o_=np.argsort(z); EE=np.concatenate([E[o_],ex]).astype(np.int32) if len(ex) else E[o_].astype(np.int32); LL=np.concatenate([L[o_],el]) if len(ex) else L[o_]
# where it is held
zt=v[:,2]; top=zt.max()
if kind=='shirt': col=np.flatnonzero(~main&(zt>top-.12)); r=cKDTree(v[col if len(col)>50 else np.flatnonzero(zt>top-.035)]).query(v)[0]; goal=1-ss(.0,num('hold',.055),r)
elif kind=='trousers': goal=1-ss(.05,num('hold',.13),top-zt); goal=np.maximum(goal,.0)
else: goal=1-ss(.25,.75,armw)
low=np.zeros(n)
if kind=='shirt': low=np.where(main,1-ss(.004,.022,zt-v[main,2].min()),0)*num('hem',1.)
if kind=='trousers': low=1-ss(.012,.05,zt-zt.min())
if kind=='sleeves': 
    for s,w in arm.items(): z=w>.5; e_=zt[z].min(); low=np.maximum(low,np.where(z,1-ss(.008,.03,zt-e_),0))
@njit(fastmath=True,cache=True)
def run(x,v,ya,yb,na,nb,f0,f1,M,dt,g,w,E,L,ae,H,K,ah,nn,goal,low,drag,mu,tol,sw,num_soft,push,fast):
    n=len(x); px=np.empty_like(x); ed=np.exp(-drag*dt); a_=ae/(dt*dt); T_=M*dt; hits=0
    for s in range(M):
        f=f0+(f1-f0)*(s+1)/M; vf=(f1-f0)/T_
        for i in range(n):
            j=nn[i]
            for k in range(3):
                vb=(yb[j,k]-ya[j,k])*vf; px[i,k]=x[i,k]; q=v[i,k]-(g*dt if k==2 else 0.); q=vb+(q-vb)*ed; x[i,k]+=q*dt
        ne=len(E); up=True
        for e_ in range(ne):
            e=e_ if up else ne-1-e_; i,j=E[e,0],E[e,1]; d0,d1,d2=x[i,0]-x[j,0],x[i,1]-x[j,1],x[i,2]-x[j,2]; l=np.sqrt(d0*d0+d1*d1+d2*d2)
            if l<1e-9: continue
            C=l-L[e]
            if L[e]<2.5e-4 and l<L[e]: continue
            C=l-L[e]; q=a_ if C>0 else a_*num_soft; u=-C/(w[i]+w[j]+q)/l; x[i,0]+=w[i]*u*d0; x[i,1]+=w[i]*u*d1; x[i,2]+=w[i]*u*d2; x[j,0]-=w[j]*u*d0; x[j,1]-=w[j]*u*d1; x[j,2]-=w[j]*u*d2
        nh=len(H)
        for e_ in range(nh):
            e=e_ if up else nh-1-e_; a,b,c,d=H[e,0],H[e,1],H[e,2],H[e,3]; ka,kb,kc,kd=K[e,0],K[e,1],K[e,2],K[e,3]; den=w[a]*ka*ka+w[b]*kb*kb+w[c]*kc*kc+w[d]*kd*kd+ah[e]/(dt*dt)
            for k in range(3): l=-(ka*x[a,k]+kb*x[b,k]+kc*x[c,k]+kd*x[d,k])/den; x[a,k]+=w[a]*ka*l; x[b,k]+=w[b]*kb*l; x[c,k]+=w[c]*kc*l; x[d,k]+=w[d]*kd*l
        for i in range(n):
            j=nn[i]; r=1-f; n0,n1,n2=na[j,0]*r+nb[j,0]*f,na[j,1]*r+nb[j,1]*f,na[j,2]*r+nb[j,2]*f; y0,y1,y2=ya[j,0]*r+yb[j,0]*f,ya[j,1]*r+yb[j,1]*f,ya[j,2]*r+yb[j,2]*f; d=(x[i,0]-y0)*n0+(x[i,1]-y1)*n1+(x[i,2]-y2)*n2
            if d<tol and d>-.02:
                hits+=1; p=min(tol-d,push*dt); x[i,0]+=p*n0; x[i,1]+=p*n1; x[i,2]+=p*n2; t0,t1,t2=x[i,0]-px[i,0]-(yb[j,0]-ya[j,0])*vf*dt,x[i,1]-px[i,1]-(yb[j,1]-ya[j,1])*vf*dt,x[i,2]-px[i,2]-(yb[j,2]-ya[j,2])*vf*dt; q=t0*n0+t1*n1+t2*n2; t0-=q*n0; t1-=q*n1; t2-=q*n2; l=np.sqrt(t0*t0+t1*t1+t2*t2)
                if l>1e-12: c=min(1.,mu*p/l); x[i,0]-=c*t0; x[i,1]-=c*t1; x[i,2]-=c*t2
            h=low[i]*.004
            if h>0: x[i,2]+=h*((ya[i,2]*r+yb[i,2]*f)-x[i,2])                                    # the hem keeps its height, but may move sideways
            h=goal[i]*.35
            if h>0:
                for k in range(3): x[i,k]+=h*((ya[i,k]*r+yb[i,k]*f)-x[i,k])
            q=0.
            for k in range(3): v[i,k]=(x[i,k]-px[i,k])/dt; q+=v[i,k]*v[i,k]
            if q>fast*fast:
                q=fast/np.sqrt(q)
                for k in range(3): v[i,k]*=q
    return hits/(M*n)
num_soft=num('soft',6.)
Tc=num('time',1.09); M=int(num('steps',110)); dt=Tc/NP/M; ae=1/num('stretch',240.); rng=np.random.default_rng(5); x=Y[0]+NY[0]*.002+rng.normal(0,.0004,Y[0].shape); vel=np.zeros_like(x); PART=5; X=[]; g=9.81
limb={s_l:W[:,[i for i,b in enumerate(bn) if b.endswith('.'+s_l) and b.startswith(('upperarm','lowerarm','wrist','metacarpal','finger') if kind!='trousers' else ('upperleg','lowerleg','foot','toe'))]].sum(1) for s_l in 'LR'}; cl=np.where(limb['L']>.5,1,np.where(limb['R']>.5,2,0)); SETS=[np.flatnonzero(limb['L']+limb['R']<.85),np.flatnonzero(limb['L']>.15),np.flatnonzero(limb['R']>.15)]; MINE=[np.flatnonzero(cl==k) for k in range(3)]; print('trunk and limbs',[len(q) for q in MINE],flush=True)
def nearest(y):
    nn=np.zeros(n,np.int32)
    for a_,b_ in zip(MINE,SETS):
        if len(a_): nn[a_]=b_[cKDTree(y[b_]).query(x[a_])[1]]                              # a sleeve lies on the arm, the rest on the trunk
    return nn
L1=LL.copy(); d_=np.linalg.norm(v[E[o_]]@np.zeros((3,1)),axis=1) if False else np.linalg.norm(v[E[o_][:,0]]-v[E[o_][:,1]],axis=1); L1[:len(d_)]=d_; LN=LL.copy()
def step(p0,p1,ff,hold=False):
    ya,yb,na,nb_=Y[p0],Y[p1],NY[p0],NY[p1]; h=0
    for q in range(PART):
        f=(q+.5)/PART if not hold else 0.; nn=nearest(ya*(1-f)+yb*f); h+=run(x,vel,ya,yb,na,nb_,(q/PART if not hold else 0.),((q+1)/PART if not hold else 0.),M//PART,dt,g,w_,EE,LN,ae,H,K,ah,nn,goal,low,ff,num("mu",.35),num("tol",.0006),q,num_soft,num('push',.5),num('fast',4.))/PART
    return h
t0=time.time(); ns=int(num('settle',1.2)/(Tc/NP)); 
for k in range(ns): q=min(1.,k/(ns*.45)); LN[:]=L1*(1-q)+LL*q; h=step(0,0,14. if k<ns*.7 else 5.,True)
print('settled',round(time.time()-t0,1),'s, touching',round(h*100),'%, off the old surface mm',np.percentile(np.sum((x-Y[0])*NY[0],1)*1000,[1,25,50,75,95,99.5]).round(1),'speed mm/s',round(float(np.percentile(np.linalg.norm(vel,axis=1),95)*1000),1),flush=True)
if 'why' in kv:
    sp=np.linalg.norm(vel,axis=1); st_=np.linalg.norm(x[EE[:,0]]-x[EE[:,1]],axis=1)/LN
    for nm,z in(('held',goal>.5),('sleeves',(cl>0)&(goal<.1)),('trunk',(cl==0)&main&(goal<.1)),('small pieces',~main&(goal<.1))): z.any() and print('  ',nm,int(z.sum()),'speed m/s 50 90 99 %',np.percentile(sp[z],[50,90,99]).round(2))
    print('   thread length/pattern',np.percentile(st_,[.5,5,50,95,99.5]).round(2),flush=True)
if 'try' in kv: np.savez(P[:-4]+'_try.npz',x=x,y=Y[0],t=t,v=v); sys.exit()
turns=int(num('turns',3))
for c in range(turns):
    for p in range(NP): X.append(x.copy()); step(p,(p+1)%NP,num('drag',4.))
    print('step cycle',c+1,round(time.time()-t0,1),'s',flush=True)
X.append(x.copy()); X=np.array(X); e=X[(turns-1)*NP:turns*NP]; b=X[(turns-2)*NP:(turns-1)*NP]; q=ss(NP-14,NP,np.arange(NP))[:,None,None]; X_=e*(1-q)+b*q; print('repeat error mm',round(float(np.linalg.norm(X[-1]-X[(turns-1)*NP],axis=1).mean()*1000),2),flush=True)
if kind=='shirt' and 'BAND' in globals():
    d=np.linalg.norm(v[BAND][:,None,:2]-v[RIM][None,:,:2],axis=2); wb=np.exp(-(d/.012)**2/2)*(1+0*d); wb+=1e-9*np.exp(-d/.02); wb/=wb.sum(1,keepdims=True); gap=np.maximum(0,(wb@v[RIM][:,2])*0+0); tp=np.zeros(len(BAND)); dd=np.linalg.norm(v[BAND][:,None,:2]-v[BAND][None,:,:2],axis=2); tp=np.where(dd<.012,v[BAND][None,:,2],-9).max(1); rise=np.maximum(wb@v[RIM][:,2]+.004-tp,0); rise=(np.exp(-(dd/.02)**2/2)@rise)/np.exp(-(dd/.02)**2/2).sum(1); out=N0[BAND]*s_*.0012; X_=X_.copy(); X_[:,BAND]=Y[:,BAND]+np.einsum('br,prk->pbk',wb,X_[:,RIM]-Y[:,RIM])+np.array([0,0,1.])*rise[None,:,None]+out[None]; print('hem band follows the rim, lifted by mm',(np.percentile(rise,[10,50,100])*1000).round(1),flush=True)
f=np.einsum('pnij,pnj->pni',np.linalg.inv(A_[...,:3]),X_-A_[...,3])-v; f=.25*np.roll(f,1,0)+.5*f+.25*np.roll(f,-1,0); st_=np.linalg.norm(X_[0][E[:,0]]-X_[0][E[:,1]],axis=1)/L; print('threads: length against pattern',np.percentile(st_,[1,50,99]).round(3),'folds mm',np.percentile(np.linalg.norm(f,axis=2)*1000,[50,90,99,100]).round(1),flush=True)
np.savez(P[:-4]+'_done.npz',v=v.astype(np.float32),t=t.astype(np.int32),i=I.astype(np.int16),w=Q.astype(np.float32),f=f.astype(np.float16),obj=R['obj'],**corner,**at); print('DONE',round(time.time()-t00,1),'s',flush=True)
