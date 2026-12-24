"""cloth for the passengers near the camera: the garment gets the lengths it has on the standing person, a little wider, and comes to rest on the seated one.
The old smooth garment stands for the body under it, so the new one never goes further in. Own solver as in folds.py (small steps, XPBD).
venv/bin/python py/sitfolds.py p09 [part=0 mode=shirt|sleeves wide=1.12 sleeve=1.10 long=1.02 raise=28 B=6e-6 rho=.2 settle=1.6 hold=.05 hem=.02 cuff=.0]  ->  geo/cloth/s_p09_done.npz"""
import sys,time,numpy as np
from numba import njit
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
B_=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/geo/cloth/'; a=[q for q in sys.argv[1:] if '=' not in q]; kv=dict(q.split('=') for q in sys.argv[1:] if '=' in q); name=a[0]; num=lambda k,d:float(kv.get(k,d)); t00=time.time(); ss=lambda a,b,x:(lambda q:q*q*(3-2*q))(np.clip((x-a)/(b-a),0,1)); un=lambda q:q/np.maximum(np.linalg.norm(q,axis=-1,keepdims=True),1e-12)
R=dict(np.load(B_+f's_{name}.npz')); P=np.load(B_+f'pose_{name}.npz'); D=P['D'].astype(float); bn=[str(q) for q in P['bn']]; mode=kv.get('mode','shirt')
def unpose(v,I,Q):
    """back to the standing figure"""
    A=np.einsum('nk,nkij->nij',Q.astype(float),D[I]); bad=np.abs(np.linalg.det(A[:,:,:3]))<.05; A[bad]=np.eye(4)[:3]; return np.einsum('nij,nj->ni',np.linalg.inv(A[:,:,:3]),v-A[:,:,3])
arms=lambda I,Q,s:(Q*np.isin(I,[i for i,b in enumerate(bn) if b.endswith('.'+s) and b.startswith(('upperarm','lowerarm','wrist','metacarpal','finger'))])).sum(1)
Y0,N0,I0,Q0=R['v'].astype(float),R['n'].astype(float),R['i'],R['w'].astype(float); n0=len(Y0); S0=unpose(Y0,I0,Q0)
q4=R['q']; quad=q4[:,3]>=0; el=np.concatenate([q4[quad][:,[0,1]],q4[quad][:,[1,2]],q4[quad][:,[2,3]],q4[quad][:,[3,0]],q4[~quad][:,[0,1]],q4[~quad][:,[1,2]],q4[~quad][:,[2,0]]]); lb=connected_components(coo_matrix((np.ones(len(el)),(el[:,0],el[:,1])),shape=(n0,n0)),directed=False)[1]; size=np.bincount(lb); order=np.argsort(-size); part=order[int(num('part',0))]
G=np.flatnonzero(lb==part); re=np.full(n0,-1); re[G]=np.arange(len(G)); y,N,v,I,Q=Y0[G],un(N0[G]),S0[G],I0[G],Q0[G]; n=len(G); t=re[R['t']]; t=t[(t>=0).all(1)]; q4=re[np.where(q4>=0,q4,0)]*np.where(q4>=0,1,0)+np.where(q4>=0,0,-1); q4=q4[(q4[:,:3]>=0).all(1)]; quad=q4[:,3]>=0
OV,ON=R['ov'].astype(float),un(R['on'].astype(float)); BA=np.flatnonzero((R['ok']==0)&(arms(R['oi'],R['ow'],'L')+arms(R['oi'],R['ow'],'R')>num('barm',.02))); y0=y.copy()
print(name,mode,'points',n,'of',n0,'pieces',np.sort(size)[::-1][:6],flush=True)
aw={s:arms(I,Q,s) for s in 'LR'}; armw=aw['L']+aw['R']; cl=np.where(aw['L']>.5,1,np.where(aw['R']>.5,2,0))
# threads: along the faces firm, across them soft; hinges over all triangles
E=np.unique(np.sort(np.concatenate([q4[quad][:,[0,1]],q4[quad][:,[1,2]],q4[quad][:,[2,3]],q4[quad][:,[3,0]],q4[~quad][:,[0,1]],q4[~quad][:,[1,2]],q4[~quad][:,[2,0]]]),1),axis=0); X=np.sort(np.concatenate([q4[quad][:,[0,2]],q4[quad][:,[1,3]]]),1)
if num('thin',1)>0 and armw.max()>.9:
    d,j=cKDTree(OV[BA]).query(y,k=12); j=BA[j]; g=((ON[j]*N[:,None]).sum(-1)>.3); f=np.where(g.any(1),g.argmax(1),0); j=j[np.arange(n),f]; gap=np.where(g.any(1),((y-OV[j])*ON[j]).sum(1),0); gap=np.clip(gap-num('room',.0040),-num('room',.0040),.04); M_=coo_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)).tocsr(); dg=np.asarray(M_.sum(1))
    for _ in range(25): q=M_@gap/dg[:,0]; gap=np.minimum(gap,q)*.5+.5*q
    gap*=num('thin',1)*ss(num('t0',.04),num('t1',.45),armw); y=y0-N*gap[:,None]; print('   room between sleeve and arm mm',np.percentile(gap[armw>.95]*1000,[10,50,90]).round(1),flush=True)
wide,long,slv=num('wide',1.12),num('long',1.02),num('sleeve',1.10); slong=num('slong',long); AX=np.zeros((n,3)); up=v.copy(); th=np.radians(num('raise',28))
for s,w in aw.items():
    z=(w>.35)&(w<.65)
    if z.sum()<5: continue
    c=v[z].mean(0); sg=np.sign(c[0]-v[:,0].mean()); r=np.array([[np.cos(th*sg),0,np.sin(th*sg)],[0,1,0],[-np.sin(th*sg),0,np.cos(th*sg)]]); r=r if (r@np.array([sg,0,0]))[2]>0 else r.T; up+=w[:,None]*((v-c)@r.T+c-v); far=v[(w>.9)&(np.abs(v[:,0]-c[0])>np.percentile(np.abs(v[w>.9][:,0]-c[0]),90))].mean(0); AX[w>.02]=un((far-c)[None])[0]; print('   sleeve',s,'from',c.round(2),'to',far.round(2),flush=True)
def lens(E):
    d=v[E[:,0]]-v[E[:,1]]; g=np.linalg.norm(d,axis=1); k=np.clip(armw[E].mean(1),0,1); ax=AX[E[:,0]]; l=(d*ax).sum(1); s1=np.sqrt((d[:,:2]**2).sum(1)*wide**2+d[:,2]**2*long**2)/np.maximum(g,1e-9); s3=np.sqrt(l**2*slong**2+np.maximum(g**2-l**2,0)*slv**2)/np.maximum(g,1e-9); s2=s1*(1-k)+s3*k; return np.linalg.norm(up[E[:,0]]-up[E[:,1]],axis=1)*s2
now=lambda E:np.linalg.norm(y0[E[:,0]]-y0[E[:,1]],axis=1); cap=num('cap',1.6)
def pattern(E): l0=now(E); return np.clip(lens(E),l0*.94,l0*cap+2e-4)                                 # skinning is wrong right in the armpit: never far from what lies there now
LE,LX=np.maximum(pattern(E),1.5e-4),np.maximum(pattern(X),1.5e-4); print('pattern against the garment as it lies',np.percentile(LE/np.maximum(now(E),1e-9),[2,25,50,75,98]).round(2),flush=True)
key=lambda E:E[:,0].astype(np.int64)*n+E[:,1]; al=np.concatenate([E,X]); ll=np.concatenate([LE,LX]); o=np.argsort(key(al)); ks,ls=key(al)[o],ll[o]
def Lof(i,j): k=np.minimum(i,j).astype(np.int64)*n+np.maximum(i,j); p=np.clip(np.searchsorted(ks,k),0,len(ks)-1); assert (ks[p]==k).all(); return ls[p]
fl=(np.cross(y[t[:,1]]-y[t[:,0]],y[t[:,2]]-y[t[:,0]])*N[t].mean(1)).sum(1); print('   faces turned the wrong way',int((fl<0).sum()),'of',len(t)); la,lb_,lc=Lof(t[:,1],t[:,2]),Lof(t[:,2],t[:,0]),Lof(t[:,0],t[:,1]); cs=lambda x,y,z:np.clip((x*x+y*y-z*z)/(2*x*y),-.99,.99); cot=lambda c:c/np.sqrt(1-c*c); cA,cB,cC=cs(lb_,lc,la),cs(la,lc,lb_),cs(la,lb_,lc); ar=np.maximum(.5*lb_*lc*np.sqrt(1-cA*cA),1e-10); CT=np.stack([cot(cA),cot(cB),cot(cC)],1)
m_=np.zeros(n); [np.add.at(m_,t[:,k],ar/3) for k in range(3)]; m_*=num('rho',.20); m_=np.maximum(m_,np.median(m_)*.2); w_=1/m_
e3=np.concatenate([t[:,[1,2]],t[:,[2,0]],t[:,[0,1]]]); fs=np.tile(np.arange(len(t)),3); U,iv=np.unique(np.sort(e3,1),axis=0,return_inverse=True); iv=iv.ravel(); o_=np.argsort(iv,kind='stable'); c_=np.bincount(iv,minlength=len(U)); st=np.r_[0,np.cumsum(c_)[:-1]]; q=np.flatnonzero(c_==2); f1,f2=fs[o_[st[q]]],fs[o_[st[q]+1]]; a_,b_=U[q,0],U[q,1]; at_=lambda f,p:CT[f,(t[f]==p[:,None]).argmax(1)]; opp=lambda f:t[f].sum(1)-a_-b_
c1,c2,c3,c4=at_(f1,a_),at_(f2,a_),at_(f1,b_),at_(f2,b_); H=np.stack([a_,b_,opp(f1),opp(f2)],1).astype(np.int32); K=np.stack([c3+c4,c1+c2,-(c1+c3),-(c2+c4)],1); ah=(ar[f1]+ar[f2])/(3*num('B',6e-6)); ok=np.abs(K).max(1)<40; H,K,ah=H[ok],K[ok],ah[ok]
rim=np.unique(U[c_==1]); er=U[c_==1]; rl=connected_components(coo_matrix((np.ones(len(er)),(er[:,0],er[:,1])),shape=(n,n)),directed=False)[1]; loops=[g for g in (np.flatnonzero(rl==k) for k in np.unique(rl[rim])) if len(g)>6]; [print('   open rim',len(g),'middle standing',v[g].mean(0).round(2),flush=True) for g in loops]
# seams that only lie on each other are sewn together
T=cKDTree(y0[rim]); pr=T.query_pairs(num('seam',.0025),output_type='ndarray'); pr=rim[pr] if len(pr) else np.zeros((0,2),int); far=np.linalg.norm(v[pr[:,0]]-v[pr[:,1]],axis=1)<.03; sew=pr[far] if len(pr) else pr; se=np.where(now(sew)<.0025,.0015,now(sew)) if len(sew) else np.zeros(0); hv=np.isin(key(np.sort(sew,1)),ks) if len(sew) else np.zeros(0,bool); sew,se=sew[~hv],se[~hv]; print('   stitches',len(sew),flush=True)
# what holds it
goal=np.zeros(n); others=np.setdiff1d(np.arange(n0),G); LOW=[k for k in range(len(size)) if k!=part and size[k]>1000 and S0[lb==k][:,2].max()<v[:,2].min()+.35]; top=v[:,2].max()
near=lambda pts,h0,h1:1-ss(h0,h1,cKDTree(pts).query(v)[0]) if len(pts) else np.zeros(n)
tr=np.concatenate([g for g in loops if armw[g].mean()<.6]); hi,lo=v[tr][:,2].max(),v[tr][:,2].min(); neck=tr[v[tr][:,2]>hi-num('neckz',.13)]; low=tr[v[tr][:,2]<lo+num('hemz',.05)]; print('   held: collar',len(neck),'hem',len(low),'height standing',lo.round(2),hi.round(2),flush=True); goal=np.maximum(goal,near(v[neck],num('neck0',.004),num('hold',.05)))
oc=others[(S0[others][:,2]>top-.14)&(R['w'][others].sum(1)>.5)] if len(others) else others
if len(oc) and mode=='shirt': goal=np.maximum(goal,near(S0[oc],.002,num('hold',.05)))
goal=np.maximum(goal,num('hemk',.995)*near(v[low],num('hem',.02)*.5,num('hem',.02)*2))
for g in loops:
    if armw[g].mean()>.9 and num('cuff',0)>0: goal=np.maximum(goal,num('cuffk',.7)*near(v[g],num('cuff',0)*.6,num('cuff',0)*1.6))
if mode=='sleeves': goal=np.maximum(goal,1-ss(num('from',.10),num('to',.55),armw))
for q in kv.get('pin','').split(';'):                                                      # places that stay as they are: x,y,z,radius on the seated figure
    if q: c=[float(k) for k in q.split(',')]; goal=np.maximum(goal,1-ss(c[3]*.6,c[3],np.linalg.norm(y-np.array(c[:3]),axis=1)))
# what else is in the way: the arms for the trunk, trunk and legs for the sleeves, never what is its neighbour anyway
OS=unpose(OV,R['oi'],R['ow'].astype(float)); oa=np.where(arms(R['oi'],R['ow'],'L')>.5,1,np.where(arms(R['oi'],R['ow'],'R')>.5,2,0)); OV=np.r_[OV,y]; ON=np.r_[ON,N]; OS=np.r_[OS,v]; oa=np.r_[oa,cl]
UN=np.flatnonzero(np.r_[R['ok']>0,np.zeros(n,bool)]) if num('over',1) else np.zeros(0,int)
OT=np.array([k for k in others if lb[k] in LOW],int) if len(LOW) else np.zeros(0,int)
if len(OT) and num('over',1): UN=np.r_[UN,len(OV)+np.arange(len(OT))]; OV=np.r_[OV,Y0[OT]]; ON=np.r_[ON,un(N0[OT])]; OS=np.r_[OS,S0[OT]]; oa=np.r_[oa,np.zeros(len(OT),int)]; print('   under the hem',len(OT),'points of the same outfit')
SET=[np.flatnonzero(oa>0),np.flatnonzero(oa!=1),np.flatnonzero(oa!=2)]; BO=np.flatnonzero(np.r_[R['ok']==0,np.zeros(len(OV)-len(R['ok']),bool)]) if num('body',1) else np.zeros(0,int); TB=cKDTree(OV[BO]) if len(BO) else None; OWN=[np.flatnonzero(armw<.85),np.flatnonzero(aw['L']>.15),np.flatnonzero(aw['R']>.15)]; MINE=[np.flatnonzero(cl==k) for k in range(3)]
def touch(x):
    nn=np.zeros(n,np.int32); oo=np.full((n,3),-1,np.int32)
    if len(BO): c=np.cross(x[t[:,1]]-x[t[:,0]],x[t[:,2]]-x[t[:,0]]); cn=np.zeros((n,3)); [np.add.at(cn,t[:,k],c) for k in range(3)]; cn=un(cn); d,j=TB.query(x,k=6,distance_upper_bound=.035); g=np.isfinite(d); j=BO[np.where(g,j,0)]; g&=(ON[j]*cn[:,None]).sum(-1)>.35; f=g.argmax(1); oo[:,2]=np.where(g.any(1),j[np.arange(n),f],-1)
    for k in range(3):
        m=MINE[k]
        if not len(m): continue
        c=OWN[k]; d,j=cKDTree(y[c]).query(x[m],k=8); j=c[j]; ok=(N[j]*N[m][:,None]).sum(-1)>.25; f=np.where(ok.any(1),ok.argmax(1),0); nn[m]=j[np.arange(len(m)),f]
        c=SET[k]
        if len(c): d,j=cKDTree(OV[c]).query(x[m],k=1,distance_upper_bound=.03); g=np.isfinite(d); jj=c[np.where(g,j,0)]; g&=np.linalg.norm(OS[jj]-v[m],axis=1)>.10; oo[m,0]=np.where(g,jj,-1)
        if k==0 and len(UN): d,j=cKDTree(OV[UN]).query(x[m],k=1,distance_upper_bound=.03); g=np.isfinite(d); jj=UN[np.where(g,j,0)]; g&=((ON[jj]*N[m]).sum(1)>.2)&(np.linalg.norm(OS[jj]-v[m],axis=1)<.12); oo[m,1]=np.where(g,jj,-1)
    return nn,oo
@njit(fastmath=True,cache=True)
def run(x,vel,y,y0,N,OV,ON,nn,oo,M,dt,w,E,L,ae,X,LX,ax,sew,se,H,K,ah,goal,drag,mu,tol,soft,push,fast):
    n=len(x); px=np.empty_like(x); ed=np.exp(-drag*dt); a_=ae/(dt*dt); b_=ax/(dt*dt); g=9.81
    for s in range(M):
        for i in range(n):
            for k in range(3): px[i,k]=x[i,k]; vel[i,k]=(vel[i,k]-(g*dt if k==2 else 0.))*ed; x[i,k]+=vel[i,k]*dt
        for e in range(len(E)):
            i,j=E[e,0],E[e,1]; d0,d1,d2=x[i,0]-x[j,0],x[i,1]-x[j,1],x[i,2]-x[j,2]; l=np.sqrt(d0*d0+d1*d1+d2*d2)
            if l<1e-9: continue
            C=l-L[e]; q=a_ if C>0 else a_*soft; u=-C/(w[i]+w[j]+q)/l; x[i,0]+=w[i]*u*d0; x[i,1]+=w[i]*u*d1; x[i,2]+=w[i]*u*d2; x[j,0]-=w[j]*u*d0; x[j,1]-=w[j]*u*d1; x[j,2]-=w[j]*u*d2
        for e in range(len(X)):
            i,j=X[e,0],X[e,1]; d0,d1,d2=x[i,0]-x[j,0],x[i,1]-x[j,1],x[i,2]-x[j,2]; l=np.sqrt(d0*d0+d1*d1+d2*d2)
            if l<1e-9: continue
            C=l-LX[e]; q=b_ if C>0 else b_*soft; u=-C/(w[i]+w[j]+q)/l; x[i,0]+=w[i]*u*d0; x[i,1]+=w[i]*u*d1; x[i,2]+=w[i]*u*d2; x[j,0]-=w[j]*u*d0; x[j,1]-=w[j]*u*d1; x[j,2]-=w[j]*u*d2
        for e in range(len(sew)):
            i,j=sew[e,0],sew[e,1]; d0,d1,d2=x[i,0]-x[j,0],x[i,1]-x[j,1],x[i,2]-x[j,2]; l=np.sqrt(d0*d0+d1*d1+d2*d2)
            if l<=se[e]: continue
            u=-(l-se[e])/(w[i]+w[j]+a_)/l; x[i,0]+=w[i]*u*d0; x[i,1]+=w[i]*u*d1; x[i,2]+=w[i]*u*d2; x[j,0]-=w[j]*u*d0; x[j,1]-=w[j]*u*d1; x[j,2]-=w[j]*u*d2
        for e in range(len(H)):
            a,b,c,d=H[e,0],H[e,1],H[e,2],H[e,3]; ka,kb,kc,kd=K[e,0],K[e,1],K[e,2],K[e,3]; den=w[a]*ka*ka+w[b]*kb*kb+w[c]*kc*kc+w[d]*kd*kd+ah[e]/(dt*dt)
            for k in range(3): l=-(ka*x[a,k]+kb*x[b,k]+kc*x[c,k]+kd*x[d,k])/den; x[a,k]+=w[a]*ka*l; x[b,k]+=w[b]*kb*l; x[c,k]+=w[c]*kc*l; x[d,k]+=w[d]*kd*l
        for i in range(n):
            for r in range(3):
                j=oo[i,r]
                if j<0: continue
                am=.0030 if r==2 else .0015
                d=(x[i,0]-OV[j,0])*ON[j,0]+(x[i,1]-OV[j,1])*ON[j,1]+(x[i,2]-OV[j,2])*ON[j,2]
                if d<am and d>-.028:
                    p=min(am-d,push*dt)
                    for k in range(3): x[i,k]+=p*ON[j,k]
            j=nn[i]; n0,n1,n2=N[j,0],N[j,1],N[j,2]; d=(x[i,0]-y[j,0])*n0+(x[i,1]-y[j,1])*n1+(x[i,2]-y[j,2])*n2
            if d<tol and d>-.02:
                p=min(tol-d,push*dt); x[i,0]+=p*n0; x[i,1]+=p*n1; x[i,2]+=p*n2; t0,t1,t2=x[i,0]-px[i,0],x[i,1]-px[i,1],x[i,2]-px[i,2]; q=t0*n0+t1*n1+t2*n2; t0-=q*n0; t1-=q*n1; t2-=q*n2; l=np.sqrt(t0*t0+t1*t1+t2*t2)
                if l>1e-12: c=min(1.,mu*p/l); x[i,0]-=c*t0; x[i,1]-=c*t1; x[i,2]-=c*t2
            h=goal[i]
            if h>.995:
                for k in range(3): x[i,k]=y0[i,k]
            elif h>0:
                for k in range(3): x[i,k]+=h*h*.35*(y0[i,k]-x[i,k])
            q=0.
            for k in range(3): vel[i,k]=(x[i,k]-px[i,k])/dt; q+=vel[i,k]*vel[i,k]
            if q>fast*fast:
                q=fast/np.sqrt(q)
                for k in range(3): vel[i,k]*=q
z=-v[E].mean(1)[:,2]; o=np.argsort(z); E,LE=E[o],LE[o]; o=np.argsort(-v[X].mean(1)[:,2]); X,LX=X[o],LX[o]; l1,l2=now(E),now(X); dt=num('dt',.00031); PART=22; ns=int(num('settle',1.6)/dt/PART); rng=np.random.default_rng(5); x=y0+N*.0012*(1-goal[:,None])+rng.normal(0,.0003,y.shape)*(1-goal[:,None]); vel=np.zeros_like(x); t0=time.time()
for k in range(ns):
    f=min(1.,k/(ns*num('grow',.45))); nn,oo=touch(x); dr=num('drag',9.) if k<ns*.8 else 30.
    run(x,vel,y,y0,N,OV,ON,nn,oo,PART,dt,w_,E.astype(np.int32),l1*(1-f)+LE*f,1/num('stretch',240.),X.astype(np.int32),l2*(1-f)+LX*f,1/num('shear',30.),sew.astype(np.int32),se,H,K,ah,goal,dr,num('mu',.35),num('tol',.0006),num('soft',40.),num('push',.5),num('fast',3.))
    if k%max(1,ns//6)==ns//6-1: sp=np.linalg.norm(vel,axis=1); print('  time s',round((k+1)*PART*dt,2),'took',round(time.time()-t0),'s; speed mm/s',(np.percentile(sp,[50,95])*1000).round(1),'folds mm',np.percentile(np.linalg.norm(x-y0,axis=1)*1000,[50,90,99]).round(1),flush=True)
M_=coo_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)).tocsr(); dg=np.asarray(M_.sum(1)); d=x-y0
for _ in range(int(num('calm',2))): d=d+.5*(1-goal[:,None])*(M_@d/dg-d)
x=y0+d; sl=np.linalg.norm(x[E[:,0]]-x[E[:,1]],axis=1)/LE; print('threads against pattern',np.percentile(sl,[1,50,99]).round(2),'further in than before mm',round(float(-((x-y0)*N).sum(1).min()*1000),1),flush=True)
O=Y0.copy(); O[G]=x
if len(others):                                                                            # collar, hem band and buttons go with the cloth they are sewn to
    e,j=cKDTree(y0).query(Y0[others],k=6); w=1/(e+.0015)**2; w/=w.sum(1,keepdims=True); m=(d[j]*w[...,None]).sum(1)*(1-ss(.012,.045,e[:,0]))[:,None]; b=size[lb[others]]<200
    for k in np.unique(lb[others][b]): m[lb[others]==k]=m[lb[others]==k].mean(0)
    O[others]=Y0[others]+m
np.savez(B_+f's_{name}{kv.get("tag","")}_done.npz',x=O.astype(np.float32),y=Y0.astype(np.float32),t=R['t'],obj=R['obj']); print('DONE',name,round(time.time()-t00,1),'s',flush=True)
