"""the cloth of the terrace falls into its folds by itself: canopies of the parasols (panels cut flat, sewn at the ribs, valance), the cloths on the tables, the shawl over a chair.
A solver of its own (points on threads), needs no Blender:   OMP_NUM_THREADS=1 b3d/venv/bin/python -W ignore st_terrace_cloth.py [names]      the results lie in b3d/geo/st_terrace_cloth.npz
Every piece: P places (rows, columns, 3), UV metres on the flat cloth, L what belongs to it"""
import sys,os,math,time; sys.dont_write_bytecode=True; import numpy as np
B='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; OUT=B+'geo/st_terrace_cloth.npz'
NC,NR,NV=44,36,8; T0=.055                                                               # columns of a panel, rows from the crown to the rim, rows of the valance; where the cloth begins at the crown (part of the rib)
def rib(kind):
    """the frame of a parasol: radius of the hub, height of the hub over the rim, radius of the tips, depth of the valance, fullness of the cloth, slack along, seed. Heights are measured from the rim of the open parasol"""
    return dict(a=dict(r0=.045,h=.56,R=1.32,dv=.205,full=.010,seed=1),b=dict(r0=.045,h=.53,R=1.32,dv=.205,full=.014,seed=2),c=dict(r0=.045,h=.56,R=1.32,dv=.205,full=.009,seed=3),d=dict(r0=.045,h=.55,R=1.30,dv=.205,full=.016,seed=4,tilt=(6.5,(0.,1.,0.))),
                shut=dict(r0=.045,h=.56,R=1.32,dv=.205,full=.010,seed=5,ang=17.))[kind]
def ends(k):
    """hub and tips of the eight ribs, in metres over the rim"""
    q=rib(k); th=np.arange(8)*np.pi/4+np.pi/8; d=np.stack([np.cos(th),np.sin(th),0*th],1); hub=d*q['r0']+[0,0,q['h']]; tip=d*q['R']; L=np.linalg.norm(tip[0]-hub[0])
    if 'ang' in q: g=np.random.default_rng(q['seed']); an=np.radians(q['ang']+g.normal(0,1.3,8)); tip=hub+L*(d*np.sin(an)[:,None]-np.array([0,0,1.])*np.cos(an)[:,None])
    return hub,tip,L
def tilted(k,P):
    q=rib(k)
    if 'tilt' not in q: return P
    a,ax=q['tilt']; a=math.radians(a); c,s=math.cos(a),math.sin(a); z0=-.62; P=np.array(P,float); x,z=P[...,0].copy(),P[...,2]-z0; P[...,0]=x*c+z*s; P[...,2]=z*c-x*s+z0; return P         # the joint of the pole lies .62 m under the rim
_R=None
def solver():
    global _R
    if _R: return _R
    import numba as nb
    @nb.njit(cache=False,fastmath=True)
    def go(x,w,ci,cj,cl,ck,steps,dt,damp,grav,kind,par,fric,wind):
        n=len(x); v=np.zeros((n,3)); p=x.copy(); m=len(ci)
        for s in range(steps):
            gu=1.+.8*math.sin(s*.021)*math.sin(s*.0083+1.)
            for i in range(n):
                if w[i]>0:
                    for k in range(3): v[i,k]*=damp
                    v[i,2]-=grav*dt; v[i,0]+=wind[0]*gu*dt; v[i,1]+=wind[1]*gu*dt
                for k in range(3): p[i,k]=x[i,k]+v[i,k]*dt if w[i]>0 else x[i,k]
            for it in range(2):
                for q in range(m):
                    c=q if (s+it)%2==0 else m-1-q; i=ci[c]; j=cj[c]; a=p[j,0]-p[i,0]; b=p[j,1]-p[i,1]; d=p[j,2]-p[i,2]; l=math.sqrt(a*a+b*b+d*d)+1e-9; ws=w[i]+w[j]
                    if ws==0: continue
                    e=(l-cl[c])/l
                    if ck[c]<0:                                                           # threads that only keep apart (bending)
                        if e>0: continue
                        e*=-ck[c]
                    else: e*=ck[c]
                    e/=ws; p[i,0]+=a*e*w[i]; p[i,1]+=b*e*w[i]; p[i,2]+=d*e*w[i]; p[j,0]-=a*e*w[j]; p[j,1]-=b*e*w[j]; p[j,2]-=d*e*w[j]
                if kind==1:                                                              # a round table with a pole
                    R=par[0]; th=par[1]
                    for i in range(n):
                        r=math.hypot(p[i,0],p[i,1]); z=p[i,2]
                        if r<R+.004 and z<.0025 and z>-th-.004:
                            if R+.004-r<.0025-z and r>1e-6: f=(R+.004)/r; p[i,0]*=f; p[i,1]*=f; p[i,2]=x[i,2]+(p[i,2]-x[i,2])*.6
                            else: p[i,2]=.0025; p[i,0]=x[i,0]+(p[i,0]-x[i,0])*fric; p[i,1]=x[i,1]+(p[i,1]-x[i,1])*fric
                        elif r<R+.004 and z<=-th-.004 and r>R-.05: f=(R+.004)/r; p[i,0]*=f; p[i,1]*=f
                elif kind==2:                                                            # the back of a chair: a round bar lying along x, with a board below it
                    for i in range(n):
                        a=p[i,1]-par[0]; b=p[i,2]-par[1]; lean=par[3]
                        yb=par[0]-lean*min(b,0.); t=p[i,1]-yb; r=par[2]
                        if abs(p[i,0])<par[4]:
                            if b>0:
                                l=math.hypot(a,b)
                                if l<r and l>1e-6: p[i,1]=par[0]+a*r/l; p[i,2]=par[1]+b*r/l; p[i,0]=x[i,0]+(p[i,0]-x[i,0])*fric; p[i,1]=x[i,1]+(p[i,1]-x[i,1])*fric; p[i,2]=max(p[i,2],x[i,2]+(p[i,2]-x[i,2])*fric)
                            elif abs(t)<r and b>-.42: p[i,1]=yb+(r if t>0 else -r)
                        if p[i,1]>par[5] and p[i,2]<par[6]: p[i,2]=par[6]; p[i,1]=x[i,1]+(p[i,1]-x[i,1])*fric
                elif kind==3:                                                            # shut: every half of a panel keeps to its side, off the pole
                    for i in range(n):
                        if w[i]==0: continue
                        k=par[7+3*i]; hx=par[8+3*i]; sd=par[9+3*i]; cx=math.cos(k); sx=math.sin(k); u=p[i,0]*cx+p[i,1]*sx; t=-p[i,0]*sx+p[i,1]*cx; t0=hx*max(u,0.)
                        lim=max(u,0.)*.4142-.0025
                        if sd!=0:
                            if (t-t0)*sd<.0022: t=t0+.0022*sd
                        if t>lim: t=lim
                        if t<-lim: t=-lim
                        if u<.052: u=.052
                        p[i,0]=u*cx-t*sx; p[i,1]=u*sx+t*cx
            for i in range(n):
                if w[i]>0:
                    for k in range(3): v[i,k]=(p[i,k]-x[i,k])/dt; x[i,k]=p[i,k]
        return x
    _R=go; return go
def threads(ix,rest,stretch=1.,shear=.5,bend=.04,span=2):
    """threads of a net of points ix (rows, columns) with their lengths from the flat cut (rows, columns, 2)"""
    I,J,D,K=[],[],[],[]
    def t(a,b,ra,rb,k): I.append(a.ravel()); J.append(b.ravel()); D.append(np.linalg.norm(ra-rb,axis=-1).ravel()); K.append(np.full(a.size,k))
    t(ix[1:],ix[:-1],rest[1:],rest[:-1],stretch); t(ix[:,1:],ix[:,:-1],rest[:,1:],rest[:,:-1],stretch); t(ix[1:,1:],ix[:-1,:-1],rest[1:,1:],rest[:-1,:-1],shear); t(ix[1:,:-1],ix[:-1,1:],rest[1:,:-1],rest[:-1,1:],shear)
    if bend: t(ix[span:],ix[:-span],rest[span:],rest[:-span],-bend); t(ix[:,span:],ix[:,:-span],rest[:,span:],rest[:,:-span],-bend)
    return [np.concatenate(q) for q in(I,J,D,K)]
def canopy(k):
    q=rib(k); g=np.random.default_rng(q['seed']); hub,tip,L=ends(k); c=2*q['R']*math.sin(math.pi/8); c0=2*q['r0']*math.sin(math.pi/8); H=math.sqrt(L*L-((c-c0)/2)**2); nr=NR+NV; N=8*NC; t=np.linspace(T0,1,NR+1); shut='ang' in q
    s=np.linspace(-1,1,NC+1); ix=np.arange((nr+1)*N).reshape(nr+1,N); X=np.zeros((nr+1,N,3)); w=np.ones((nr+1,N)); C=[]; UV=np.zeros((nr+1,8,NC+1,2)); g2=np.random.default_rng(q['seed']+50)
    for p in range(8):
        a,b=(p-1)%8,p; col=(np.arange(NC+1)+p*NC)%N; half=(c0+(c-c0)*t)/2; full=1+q['full']*g2.uniform(.6,1.5); flat=np.zeros((nr+1,NC+1,2)); flat[:NR+1,:,0]=half[:,None]*s*full; flat[:NR+1,:,1]=(t*H)[:,None]
        vv=np.arange(1,NV+1)/NV; flat[NR+1:,:,0]=c/2*full*s*(1+.075*vv[:,None]**1.3); flat[NR+1:,:,1]=H+q['dv']*vv[:,None]; UV[:,p]=flat; rest=flat.copy(); I=ix[:,col]
        for o in threads(I[:NR+1],rest[:NR+1],1.,.6,.05),threads(I[NR:],rest[NR:],1.,.5,.10,3): C.append(o)
        A=hub[a]+(tip[a]-hub[a])*t[:,None]; B_=hub[b]+(tip[b]-hub[b])*t[:,None]; m=(s+1)/2; Y=A[:,None]*(1-m)[None,:,None]+B_[:,None]*m[None,:,None]
        if shut:                                                                         # the cloth begins folded in between two ribs
            mid=np.array([math.cos(np.pi/4*p),math.sin(np.pi/4*p),0]); dep=np.sqrt(np.maximum((half*full)**2-(np.linalg.norm(A-B_,axis=1)/2)**2,0)); rr=np.linalg.norm(((A+B_)/2)[:,:2],axis=1); dep=np.minimum(dep,rr-.055); Y-=mid*(dep[:,None]*(1-np.abs(s)))[...,None]; Y[:,:,2]-=(.10*(1-np.abs(s))*t[:,None])
        else: Y[:,:,2]-=.05*(1-s**2)*t[:,None]**1.5
        d=np.array([math.cos(np.pi/4*p),math.sin(np.pi/4*p),0]); V=Y[-1][None]-np.array([0,0,1.])*(q['dv']*vv)[:,None,None]+d*(.018*np.sin(np.arange(NC+1)*2*np.pi/NC*(3 if p%2 else 4)+g.uniform(0,6))[None,:]*vv[:,None])[...,None]*(0 if shut else 1); X[:NR+1,col]=Y; X[NR+1:,col]=V
    rb=(np.arange(8)*NC+NC)%N; w[:NR+1,rb]=0; w[0]=0; X+=g.normal(0,.0006,X.shape)*w[...,None]; I,J,D,K=(np.concatenate(z) for z in zip(*C)); u=np.unique(np.sort(np.stack([I,J],1),1)*1.,axis=0,return_index=True)[1] if 0 else slice(None)
    X=tilted(k,X); par=np.zeros(7+3*X.shape[0]*N)
    if shut:
        for p in range(8):
            for j in range(NC): cc=(p*NC+j)%N; ph=g.uniform(0,6,2); par[7+3*ix[:,cc]]=np.pi/4*p; par[8+3*ix[:,cc]]=.10*np.sin(np.linspace(0,5,nr+1)+p*1.7)+.06*math.sin(p*2.3); par[9+3*ix[:,cc]]=np.sign(s[j]) if 0<j<NC and j!=NC//2 else 0
    x=solver()(X.reshape(-1,3).copy(),w.ravel(),I,J,D,K,2600,1/420.,.988,5. if shut else 1.1,3 if shut else 0,par,1.,np.array([.25,.15,0.])); P=x.reshape(nr+1,N,3); print(k,'rib %.3f'%L,'chord %.3f'%c,'lowest %.3f'%P[...,2].min(),'widest %.3f'%np.hypot(P[...,0],P[...,1]).max(),'sag in the middle of a rim %.3f'%(P[NR,rb,2].mean()-P[NR,(rb+NC//2)%N,2].mean()))
    return dict(P=P,UV=UV,hub=hub,tip=tip,L=L)
def tablecloth(k):
    side,seed,off,R=dict(cloth_a=(.92,11,(.004,.010),.375),cloth_b=(.98,12,(-.020,.012),.375),cloth_c=(.92,13,(.012,-.006),.375))[k]; n=93; g=np.random.default_rng(seed); u=np.linspace(-side/2,side/2,n); U,V=np.meshgrid(u,u); rest=np.stack([U,V],-1); ix=np.arange(n*n).reshape(n,n); X=np.stack([U+off[0],V+off[1],np.full(U.shape,.006)],-1); X[...,2]+=np.abs(g.normal(0,.0015,U.shape)); w=np.ones((n,n))
    I,J,D,K=threads(ix,rest,1.,.35,.06,3); w[-1]=1; r=np.hypot(X[...,0],X[...,1]); w[r<.05]=0; X[r<.05,2]=.0025
    lk=np.random.default_rng(seed+1); X[...,0]+=.004*np.sin(V*21+1)*lk.uniform(.5,1); x=solver()(X.reshape(-1,3).copy(),w.ravel(),I,J,D,K,3000,1/500.,.990,6.,1,np.array([R,.022]),.60,np.array([.22,.10,0.])); P=x.reshape(n,n,3); print(k,'lowest corner %.3f'%P[...,2].min(),'widest %.3f'%np.hypot(P[...,0],P[...,1]).max()); return dict(P=P,UV=rest+side/2)
def shawl(k):
    """a wool shawl thrown over the back of a chair: y is ahead, the bar lies at y0, z0 (chair axes)"""
    import json; y0,z0,lean=-.236,.826,.42; W,L=.60,1.24; nu,nv=61,125; g=np.random.default_rng(31); u=np.linspace(-W/2,W/2,nu); v=np.linspace(0,L,nv); U,V=np.meshgrid(u,v); rest=np.stack([U,V],-1); ix=np.arange(nu*nv).reshape(nv,nu); q=.70+.12*np.sin(V*3.1+.4); X=np.stack([U*q+.03,y0+(V-.68)*.97+.05*U,np.full(U.shape,z0+.022)],-1); X[...,2]+=.034*np.abs(np.sin(U*24+.9*np.sin(V*4)))*(1+.3*np.sin(V*9))+g.normal(0,.0008,U.shape)
    I,J,D,K=threads(ix,rest,1.,.35,.08,3); w=np.ones((nv,nu)); t=(np.abs(V-.68)<.006)&(np.abs(U*q)<.20); X[t,2]=z0+.0255; X[t,1]=y0; w[t]=0
    x=solver()(X.reshape(-1,3).copy(),w.ravel(),I,J,D,K,3200,1/500.,.990,6.,2,np.array([y0,z0,.024,lean,.236,y0+.06,.468]),.75,np.zeros(3)); P=x.reshape(nv,nu,3); print(k,'lowest %.3f'%P[...,2].min(),'over the bar',P[...,2].max().round(3)); return dict(P=P,UV=rest)
def main(names):
    A=dict(np.load(OUT)) if os.path.exists(OUT) else {}
    for n in names: t=time.time(); r=shawl(n) if n=='shawl' else tablecloth(n) if n[:5]=='cloth' else canopy(n); assert all(np.isfinite(q).all() for q in r.values()),n; A.update({n+'__'+a:np.asarray(b,np.float32) for a,b in r.items()}); print(n,'%.0f s'%(time.time()-t),flush=True)
    np.savez(OUT,**A)
if __name__=='__main__': main(sys.argv[1:] or ['a','b','c','d','shut','cloth_a','cloth_b','cloth_c','shawl'])
