"""everything of cloth and leather in the mail carriage falls into its folds by itself: sacks, the bag with the letters, the coat, the blanket on the straw sack, the tarpaulin, the duster.
A solver of its own (points on threads that push each other away, laid over what is inside, in front of walls), needs no Blender:
OMP_NUM_THREADS=1 b3d/venv/bin/python -W ignore st_mail_cloth.py [names]      about half a minute for each; the results are kept in b3d/geo/st_mail_cloth.npz, st_mail_soft.py only reads them.
Every piece: v places (x right, y towards the wall, z up), f faces of four, uv metres on the cloth, and what is needed to dress it. The blanket lies on the straw sack: make `straw` first"""
import sys; sys.path.insert(0,__file__.rsplit('/',1)[0]); from st_lib import *; import time
OUT=B+'geo/st_mail_cloth.npz'
def tubegrid(nu,nv): i,j=np.meshgrid(np.arange(nu),np.arange(nv-1)); a=(j*nu+i).ravel(); b=(j*nu+(i+1)%nu).ravel(); return np.stack([a,b,b+nu,a+nu],1)
def sackmesh(W,H,step,tie,rn,pleats,seed,flare=.075):
    """a flat sewn sack whose neck is tied together: start, rest shape, faces, UV of the points, rows"""
    g=np.random.default_rng(seed); nh=int(round(W/step)); nu=2*nh; nv=int(round(H/step))+1; s=np.arange(nu)/nh*W; fx=np.where(s<=W,s-W/2,1.5*W-s); fy=np.where((s>0)&(s<W),-.001,np.where(s>W,.001,0.)); t=np.arange(nv)/(nv-1)*H; th=np.pi+np.pi*s/W; a0=W/math.pi
    A=np.interp(t,[0,tie,tie+.05,tie+.20,H*.72,H],[flare,rn,rn*2.6,a0*.98,a0*1.02,W/2]); Bb=np.interp(t,[0,tie,tie+.05,tie+.20,H*.72,H-.04,H],[flare,rn,rn*2.6,a0*.98,a0*.98,a0*.42,.003]); ph=g.uniform(0,6.28,3); pl=np.cos(pleats*th+ph[0]+.7*np.sin(3*th+ph[1])); am=np.interp(t,[0,tie,tie+.10,tie+.28,H],[.45,.62,.42,.04,0.])
    z=-(t-tie)*np.interp(t,[0,H],[1.,1.]); drop=np.interp(t,[0,tie,tie+.20],[0,0,.13]); R=1+am[:,None]*pl[None]; X=np.stack([A[:,None]*np.cos(th)[None]*R,Bb[:,None]*np.sin(th)[None]*R,np.repeat((z+drop)[:,None],nu,1)],-1); X+=g.normal(0,.0008,X.shape); rest=np.stack([np.repeat(fx[None],nv,0),np.repeat(fy[None],nv,0),np.repeat(-(t-tie)[:,None],nu,1)],-1); f=tubegrid(nu,nv); q=(nv-1)*nu; i=np.arange(1,nh-1); bot=np.stack([q+i,q+i+1,q+nu-i-1,q+nu-i],1); ends=np.array([[q,q+1,q+nu-1,q+nu-1],[q+nh-1,q+nh,q+nh+1,q+nh+1]]); f=np.concatenate([f,bot]); uv=np.stack([np.repeat(s[None],nv,0),np.repeat(t[:,None],nu,1)],-1)
    return X.reshape(-1,3),rest.reshape(-1,3),np.concatenate([f]).tolist()+[e[:3].tolist() for e in ends],uv.reshape(-1,2),nu,nv,int(round(tie/H*(nv-1)))
R_={}
def keep(name,v,f,uv,**k): f=[list(q)+[q[-1]]*(4-len(q)) for q in f]; R_[name]=dict(v=np.asarray(v,np.float32),f=np.asarray(f,np.int32),uv=np.asarray(uv,np.float32),**k)
def grid2(nx,ny): i,j=np.meshgrid(np.arange(nx-1),np.arange(ny-1)); a=(j*nx+i).ravel(); return np.stack([a,a+1,a+nx+1,a+nx],1)
CR=[((-.42,-.05,0),(.714,.443,.401),3.),((.34,.0,0),(.654,.463,.461),-4.),((-.05,-.02,.462),(.734,.403,.341),6.)]                                   # crates under the tarpaulin as they are outside (st_mail_little.py: CRATES): middle of the foot, size, turn
def filling(seed,a,b,h,n,ground=.008,step=.006,ext=(.42,.42,.80),hang=False):
    """bundles of letters and small parcels in a heap: how far every place is from the heap (metres, negative inside)"""
    from scipy.ndimage import distance_transform_edt as edt,gaussian_filter as gf
    g=np.random.default_rng(seed); ax=[np.arange(-ext[0],ext[0]+step,step),np.arange(-ext[1],ext[1]+step,step),np.arange(-.06,ext[2],step)]; X,Y,Z=np.meshgrid(*ax,indexing='ij'); occ=np.zeros(X.shape,bool); z=Z-ground; k=np.clip(z/h,0,1); R=np.where(k<.18,.90+.10*np.sin(k/.18*np.pi/2),np.where(k<.60,1.,np.sqrt(np.maximum(1-((k-.60)/.44)**2.2,0)))); R=np.where(k<.34,np.sqrt(np.maximum(1-((.34-k)/.36)**2.4,0)),R) if hang else R; core=((np.abs(X)/(a*.87))**2.6+(np.abs(Y)/(b*.87))**2.6<np.maximum(R,1e-6)**2.6)&(z>0)&(z<h*.96); occ|=core
    for i in range(n):                                                                   # every bundle: a flat block somewhere at the skin of the heap
        w=g.uniform(0,2*np.pi); q=g.uniform(.05,.97); r=np.interp(q,[0,.2,.6,.8,1.],[.55,.9,1,.80,.35] if hang else [.94,1,1,.86,.35]); c=np.array([a*r*math.cos(w)*.80,b*r*math.sin(w)*.80,ground+.03+q*(h-.05)]); s=np.array([g.uniform(.055,.078),g.uniform(.038,.054),g.uniform(.012,.030)])*(1.25 if i%5==0 else 1.); yaw,tilt=g.uniform(0,np.pi),g.uniform(-.9,.9); M=np.array([[math.cos(yaw),-math.sin(yaw),0],[math.sin(yaw),math.cos(yaw),0],[0,0,1.]])@np.array([[1,0,0],[0,math.cos(tilt),-math.sin(tilt)],[0,math.sin(tilt),math.cos(tilt)]])
        d=np.stack([X-c[0],Y-c[1],Z-c[2]],-1)@M; occ|=(np.abs(d)<s).all(-1)&(z>0)&(((X/a)**2+(Y/b)**2)<1.12)
    D=np.where(occ,-(edt(occ)-.5),edt(~occ)-.5)*step; D=gf(D,.75); return D.astype(np.float64),np.array([q[0] for q in ax]),step
_RUN=None
def solver():
    global _RUN
    if _RUN: return _RUN
    import numba as nb
    @nb.njit(cache=False,fastmath=True)
    def sd(D,o0,o1,o2,h,x,y,z):
        t=min(max((x-o0)/h,0.),D.shape[0]-2.001); i0=int(t); f0=t-i0; t=min(max((y-o1)/h,0.),D.shape[1]-2.001); i1=int(t); f1=t-i1; t=min(max((z-o2)/h,0.),D.shape[2]-2.001); i2=int(t); f2=t-i2
        v=0.; gx=gy=gz=0.
        for a in range(2):
            wa=f0 if a else 1-f0
            for b in range(2):
                wb=f1 if b else 1-f1
                for c in range(2):
                    d=D[i0+a,i1+b,i2+c]; wc=f2 if c else 1-f2; v+=d*wa*wb*wc; gx+=d*(1 if a else -1)*wb*wc; gy+=d*wa*(1 if b else -1)*wc; gz+=d*wa*wb*(1 if c else -1)
        l=(gx*gx+gy*gy+gz*gz)**.5+1e-9; return v,gx/l,gy/l,gz/l
    @nb.njit(cache=False,fastmath=True)
    def run(X,V,W,C,L,S,D,o,h,planes,steps,it,gap,near,F,damp,mu,G,fr):
        n=len(X); dt=1/120.; cell=near; H=np.full(1<<17,-1,np.int64); N=np.full(n,-1,np.int64)
        for s in range(steps):
            P=X.copy()
            for i in range(n):
                if W[i]>0:
                    V[i,2]-=G*dt
                    for c in range(3): V[i,c]*=damp; X[i,c]+=V[i,c]*dt
            for k in range(it):
                for c in range(len(C)):
                    a=C[c,0]; b=C[c,1]; d0=X[a,0]-X[b,0]; d1=X[a,1]-X[b,1]; d2=X[a,2]-X[b,2]; l=(d0*d0+d1*d1+d2*d2)**.5+1e-12; e=l-L[c]; st=S[c,0] if e>0 else S[c,1]; w=W[a]+W[b]
                    if w==0 or st==0: continue
                    q=e/l*st/w; u=q*W[a]; X[a,0]-=d0*u; X[a,1]-=d1*u; X[a,2]-=d2*u; u=q*W[b]; X[b,0]+=d0*u; X[b,1]+=d1*u; X[b,2]+=d2*u
                if k%4==3:                                                             # the cloth does not go through itself
                    H[:]=-1
                    for i in range(n): c0=(int(np.floor(X[i,0]/cell))*73856093^int(np.floor(X[i,1]/cell))*19349663^int(np.floor(X[i,2]/cell))*83492791)&131071; N[i]=H[c0]; H[c0]=i
                    for i in range(n):
                        cx,cy,cz=int(np.floor(X[i,0]/cell)),int(np.floor(X[i,1]/cell)),int(np.floor(X[i,2]/cell))
                        for ax in range(-1,2):
                            for ay in range(-1,2):
                                for az in range(-1,2):
                                    j=H[((cx+ax)*73856093^(cy+ay)*19349663^(cz+az)*83492791)&131071]
                                    while j>=0:
                                        if j<i:
                                            d0=X[i,0]-X[j,0]; d1=X[i,1]-X[j,1]; d2=X[i,2]-X[j,2]; l=d0*d0+d1*d1+d2*d2
                                            if 1e-16<l<near*near:
                                                r=(F[i,0]-F[j,0])**2+(F[i,1]-F[j,1])**2+(F[i,2]-F[j,2])**2
                                                if r>near*near*3.6: l=l**.5; q=(near-l)/l*.5; X[i,0]+=d0*q; X[i,1]+=d1*q; X[i,2]+=d2*q; X[j,0]-=d0*q; X[j,1]-=d1*q; X[j,2]-=d2*q
                                                if r>near*near*3.6 and fr>0:
                                                    for c in range(3): q=((X[i,c]-P[i,c])-(X[j,c]-P[j,c]))*fr*.5; X[i,c]-=q*(W[i]>0); X[j,c]+=q*(W[j]>0)
                                        j=N[j]
                for i in range(n):
                    if W[i]==0: continue
                    t=0.; v,gx,gy,gz=sd(D,o[0],o[1],o[2],h,X[i,0],X[i,1],X[i,2])
                    if v<gap: u=gap-v; X[i,0]+=gx*u; X[i,1]+=gy*u; X[i,2]+=gz*u; t=u
                    for q in range(len(planes)):
                        e=planes[q,0]*X[i,0]+planes[q,1]*X[i,1]+planes[q,2]*X[i,2]-planes[q,3]-gap*.5
                        if e<0: X[i,0]-=planes[q,0]*e; X[i,1]-=planes[q,1]*e; X[i,2]-=planes[q,2]*e; t=max(t,-e)
                    if t>0:
                        d0=X[i,0]-P[i,0]; d1=X[i,1]-P[i,1]; d2=X[i,2]-P[i,2]; l=(d0*d0+d1*d1+d2*d2)**.5; q=min(1.,mu*t/(l+1e-9)); X[i,0]-=d0*q; X[i,1]-=d1*q; X[i,2]-=d2*q
            for i in range(n):
                for c in range(3): V[i,c]=(X[i,c]-P[i,c])/dt
        return X
    _RUN=run; return run
def full(name,seed,a,b,h,n,lean,W=.56,H=.90,step=.0140,tie=.105,rn=.034,pleats=13,wall=None,steps=520,near=.0085,turn=0.):
    """a mail sack with letters and small parcels in it stands on the floor, its neck tied"""
    t0=time.time(); X,rest,f,uv,nu,nv,jt=sackmesh(W,H,step,tie,rn,pleats,seed); D,o,hs=filling(seed+40,a,b,h,n); t=np.arange(nv)/(nv-1)*H; s=H-t; th=np.pi+np.pi*np.arange(nu)/(nu//2); g=np.random.default_rng(seed); top=h+.012; Lb=b*1.10
    # start: the seam lies under the heap, the sides stand around it, the neck above
    A=np.interp(s,[0,.03,Lb+.02,Lb+.10,H],[W/2,W/2-.004,a*1.12,a*1.10,a*1.10]); B_=np.interp(s,[0,.004,Lb,Lb+.06,H],[.002,.006,Lb,b*1.10,b*1.10]); z=np.interp(s,[0,Lb*.9,Lb+.03,H],[.0032,.0042,.030,H-Lb]); st=tie+.17; m=t<st; k=np.clip((st-t)/(st-tie),0,1); k=k*k*(3-2*k); A=np.where(m,A*(1-k)+rn*k,A); B_=np.where(m,B_*(1-k)+rn*k,B_); z=np.where(m,np.maximum(np.interp(t,[0,tie,st],[top+.27,top+.165,top+.02]),z*0),np.minimum(z,top+.02)); fl=np.clip((tie-t)/tie,0,1); A=A+fl*.035; B_=B_+fl*.035
    ph=g.uniform(0,6.28,3); pl=np.cos(pleats*th+ph[0]+.7*np.sin(3*th+ph[1])); am=np.interp(t,[0,tie,tie+.10,tie+.25,H-Lb*1.2,H],[.40,.50,.35,.07,.03,0.]); p=2.4; cs=np.stack([np.sign(np.cos(th))*np.abs(np.cos(th))**(2/p),np.sign(np.sin(th))*np.abs(np.sin(th))**(2/p)],1); R=1+am[:,None]*pl[None]; X=np.stack([A[:,None]*cs[None,:,0]*R,B_[:,None]*cs[None,:,1]*R,np.repeat(z[:,None],nu,1)],-1).reshape(-1,3)+g.normal(0,.0006,(nu*nv,3))
    I=np.arange(nu*nv).reshape(nv,nu); E=[]
    def add(p,q,stiff,comp,len_=None): p,q=np.ravel(p),np.ravel(q); l=np.linalg.norm(rest[p]-rest[q],axis=1) if len_ is None else np.full(len(p),len_); E.append((np.stack([p,q],1),l,np.tile([[stiff,comp]],(len(p),1))))
    r1=np.roll(I,-1,1); r2=np.roll(I,-2,1); du=W/(nu//2); dv=H/(nv-1); add(I,r1,1.,.9,du); add(I[:-1],I[1:],1.,.9,dv); add(I[:-1],r1[1:],.22,.10,math.hypot(du,dv)); add(r1[:-1],I[1:],.22,.10,math.hypot(du,dv)); add(I,r2,0.,.30,2*du); add(I[:-2],I[2:],0.,.30,2*dv); q=jt-1; add(I[:q],I[2:q+2],0.,.95,2*dv); add(I[:q-1],I[3:q+2],0.,.95,3*dv); i=np.arange(1,nu//2); add(I[-1,i],I[-1,nu-i],1.,1.,.0012)
    for q in(-1,0,1): j=np.arange(nu//2); add(I[jt+q,j],I[jt+q,j+nu//2],1.,0.,2*rn)                                                                 # the cord
    C,L,S=(np.concatenate([e[i] for e in E]) for i in range(3)); C=C.astype(np.int64); F=rest.copy(); F[:,1]=np.where(np.tile(np.arange(nu)>nu//2,nv),.05,0.); planes=np.array([[0,0,1.,0.]]+([wall] if wall else []),float); w=np.ones(len(X)); run=solver(); v0=np.zeros_like(X); X=X@np.array([[math.cos(turn),math.sin(turn),0],[-math.sin(turn),math.cos(turn),0],[0,0,1.]])
    jn=I[:jt+2].ravel(); X[jn,0]+=lean[0]*np.clip((X[jn,2]-top)/.2,0,2); X[jn,1]+=lean[1]*np.clip((X[jn,2]-top)/.2,0,2); X=run(X,v0,w,C,L,S,D,o,hs,planes,steps,14,.0035,near,F,.985,.75,9.81,0.); X=run(X,v0,w,C,L,S,D,o,hs,planes,120,24,.0035,near,F,.90,.9,9.81,0.); assert np.isfinite(X).all(); e=np.linalg.norm(X[C[:,0]]-X[C[:,1]],axis=1)/L; print('  %-8s %d points %.1f s  %s .. %s  threads longer than 3 %%: %d'%(name,len(X),time.time()-t0,X.min(0).round(3).tolist(),X.max(0).round(3).tolist(),(e[:nu*nv*2-nu]>1.03).sum())); keep(name,X,f,uv,nu=nu,nv=nv,jt=jt)
def net(rest,f,shear=.22,bend=.30,comp=.9):
    """threads between the points of any cloth of four-sided faces: along and across, slanting, and over two faces against folding"""
    f=np.asarray(f); e=np.stack([f,np.roll(f,-1,1)],-1).reshape(-1,2); own=np.repeat(np.arange(len(f)),4); k=np.tile(np.arange(4),len(f)); ok=e[:,0]!=e[:,1]; e,own,k=e[ok],own[ok],k[ok]; U,inv=np.unique(np.sort(e,1),axis=0,return_inverse=True); inv=inv.ravel(); E=[(U,1.,comp),(f[:,[0,2]],shear,shear*.5),(f[:,[1,3]],shear,shear*.5)]
    o=np.argsort(inv,kind='stable'); a,b=o[:-1],o[1:]; two=inv[a]==inv[b]; a,b=a[two],b[two]; B1=[]
    pre=lambda i,p:np.where(f[own[i],k[i]]==p,f[own[i],(k[i]-1)%4],f[own[i],(k[i]+2)%4])                                                   # the corner beside point p that is not on the common edge
    for j in(0,1): p=U[inv[a],j]; B1.append(np.stack([pre(a,p),pre(b,p)],1))
    E.append((np.concatenate(B1),0.,bend)); C=np.concatenate([x[0] for x in E]); S=np.concatenate([np.tile([[x[1],x[2]]],(len(x[0]),1)) for x in E]); L=np.linalg.norm(rest[C[:,0]]-rest[C[:,1]],axis=1); g=(C[:,0]!=C[:,1])&(L>1e-6); return C[g].astype(np.int64),L[g],S[g]
def boxes(L,lo,hi,step=.006,round_=.004):
    """how far every place is from some turned boxes (middle of the foot, size, turn)"""
    ax=[np.arange(l,h+step,step) for l,h in zip(lo,hi)]; P=np.stack(np.meshgrid(*ax,indexing='ij'),-1); D=np.full(P.shape[:3],9.)
    for c,z,a in L: a=math.radians(a); d=P-np.array([c[0],c[1],c[2]+z[2]/2]); q=np.stack([d[...,0]*math.cos(a)+d[...,1]*math.sin(a),-d[...,0]*math.sin(a)+d[...,1]*math.cos(a),d[...,2]],-1); q=np.abs(q)-np.array(z)/2+round_; D=np.minimum(D,np.linalg.norm(np.maximum(q,0),axis=-1)+np.minimum(q.max(-1),0)-round_)
    return D,np.array(lo,float),step
NOTHING=(np.full((2,2,2),9.),np.zeros(3),1.)
def fall(name,X,f,rest,pin=None,way=None,heap=NOTHING,planes=(),steps=400,near=.008,gap=.0035,it=14,damp=.985,mu=.6,G=9.81,shear=.22,bend=.30,calm=120,comp=.9,F=None,fr=0.,more=None):
    """a cloth falls. pin: the points that are held; way(s, their places): where the hand moves them, s runs from 0 to 1, None: let go"""
    t0=time.time(); X=np.array(X,float); rest=np.asarray(rest,float); C,L,S=net(rest,f,shear,bend,comp); C,L,S=(np.concatenate([a,b]) for a,b in zip((C,L,S),more)) if more else (C,L,S); j=np.argsort(-rest[C].mean(1)[:,2],kind='stable') if pin is not None and way is None else np.arange(len(C)); C,L,S=C[j],L[j],S[j]; w=np.ones(len(X)); P=None
    if pin is not None: w[pin]=0.; P=X[pin].copy()
    V=np.zeros_like(X); run=solver(); F=np.array(rest if F is None else F,float); planes=np.array(list(planes) or [[0,0,1.,-99.]],float); D,o,h=heap; o=np.asarray(o,float); ch=4 if way else 40
    for s in range(0,steps,ch):
        if way:
            q=way(s/steps,P)
            if q is None: w[pin]=1.
            else: w[pin]=0.; X[pin]=q; V[pin]=0.
        X=run(X,V,w,C,L,S,D,o,h,planes,ch,it,gap,near,F,damp,mu,G,fr)
    X=run(X,V,w,C,L,S,D,o,h,planes,calm,it+8,gap,near,F,.90,max(mu,.9),G,fr); assert np.isfinite(X).all(); e=np.linalg.norm(X[C[:,0]]-X[C[:,1]],axis=1)/L; st=S[:,0]==1.; print('  %-8s %d points %.1f s  %s .. %s  longest thread %.3f, median %.3f'%(name,len(X),time.time()-t0,X.min(0).round(3).tolist(),X.max(0).round(3).tolist(),np.percentile(e[st],99.5),np.median(e[st])),flush=True); return X
def sheet(L,Wd,h): nx,ny=int(L/h)+1,int(Wd/h)+1; x,y=np.linspace(-L/2,L/2,nx),np.linspace(-Wd/2,Wd/2,ny); Xg,Yg=np.meshgrid(x,y); return np.stack([Xg,Yg,Xg*0],-1).reshape(-1,3),grid2(nx,ny),np.stack([Xg,Yg],-1).reshape(-1,2),nx,ny
def firm(nx,ny,h,k,c):
    """thick cloth: points some rows apart keep their distance, so folds are round and stay up"""
    i=np.arange(nx*ny).reshape(ny,nx); C=np.concatenate([np.stack([i[:,:-k].ravel(),i[:,k:].ravel()],1),np.stack([i[:-k].ravel(),i[k:].ravel()],1)]); return C.astype(np.int64),np.full(len(C),k*h),np.tile([[0.,c]],(len(C),1))
def blanket2():
    """she slept under it on the straw sack and pushed it down to her feet when she got up. x along the sack (+x: head), y to the wall"""
    rest,f,uv,nx,ny=sheet(1.50,1.02,.0150); g=np.random.default_rng(4); X=rest.copy(); X[:,0]+=-.03; X[:,1]+=-.225; X[:,2]=.150+.016*np.sin(X[:,0]*8+2*np.sin(X[:,1]*5))*np.cos(X[:,1]*7+1)+g.normal(0,.0008,len(X))
    D,o,h=pillow(); i=np.arange(nx*ny).reshape(ny,nx); pin=np.r_[i[5:14,-8:].ravel(),i[28:36,-6:].ravel(),i[ny-13:ny-4,-8:].ravel(),i[ny//2:ny//2+7,50:58].ravel()]; wall=.300; yc=-.10; mid=np.arange(len(pin))>=len(pin)-56
    def way(s,P):                                                                          # both hands take the upper edge and push it down in folds
        if s<.10: return P
        if s>.80: return None
        t=min((s-.10)/.52,1.); t=t*t*(3-2*t); u=np.sin(P[:,1]*9)*.07; e=np.clip((s-.62)/.18,0,1); a=np.stack([P[:,0]-(.70+u)*t,yc+(P[:,1]-yc)*(1-.62*t)+.03*np.sin(t*7+P[:,1]*5),P[:,2]+.15*np.sin(min(t,.5)*np.pi)-.10*e+.03],1); m=np.stack([P[:,0]-.16*t,P[:,1]+.12*t,P[:,2]+.10*np.sin(min(t,.6)*np.pi)-.07*e],1); return np.where(mid[:,None],m,a)
    X=fall('blanket',X,f,rest,pin,way,(D,o,h),[(0,0,1.,0.),(0,-1.,0,-wall)],560,.0135,.006,16,.975,3.,shear=.08,bend=.40,calm=70,fr=.35,more=firm(nx,ny,1.50/(nx-1),4,.10)); keep('blanket',X,f,uv,nx=nx,ny=ny)
def straw2():
    """the sack she slept on: ticking around straw, pressed flat by lying on it, sewn all around"""
    from scipy.ndimage import distance_transform_edt as edt,gaussian_filter as gf; from scipy.interpolate import RegularGridInterpolator as RG
    L,Wd,h=1.20,.665,.0150; rest0,F,uv0,nx,ny=sheet(L,Wd,h); n=nx*ny; g=np.random.default_rng(12); a,b,st=.545,.290,.005; ax=[np.arange(-.70,.70,st),np.arange(-.42,.42,st),np.arange(-.03,.16,st)]; X,Y=np.meshgrid(ax[0],ax[1],indexing='ij'); lump=RG((np.linspace(-.7,.7,15),np.linspace(-.42,.42,9)),g.normal(0,1,(15,9)),method='cubic',bounds_error=False,fill_value=0.)(np.stack([X,Y],-1))
    e=np.sqrt(np.maximum(1-(np.abs(X)/a)**5,0))*np.sqrt(np.maximum(1-(np.abs(Y)/b)**4,0)); T=.092*e**.62*(1+.10*lump)*(1-.42*np.exp(-((X-.08)/.34)**2-((Y+.03)/.17)**2))*(1+.22*np.exp(-((X-.43)/.10)**2)); Z=ax[2][None,None]; occ=(Z<T[...,None])&(Z>=.002)&(e[...,None]>0); D=gf(np.where(occ,-(edt(occ)-.5),edt(~occ)-.5)*st,.9); heap=(D,np.array([q[0] for q in ax]),st)
    rest=np.concatenate([rest0+[0,0,.0015],rest0-[0,0,.0015]]); idx=np.arange(n).reshape(ny,nx); loop=np.concatenate([idx[0,:-1],idx[:-1,-1],idx[-1,:0:-1],idx[:0:-1,0]]); f=np.concatenate([F,F[:,::-1]+n,np.array([[p+n,q+n,q,p] for p,q in zip(loop,np.roll(loop,-1))])]); ed=1-np.maximum(np.abs(rest0[:,0])/(L/2),np.abs(rest0[:,1])/(Wd/2)); up=np.clip(ed/.16,0,1)**.7; P=np.concatenate([rest0*[.955,.93,1]+np.c_[0*up,0*up,.012+.108*up],rest0*[.955,.93,1]+np.c_[0*up,0*up,.010-.007*up]])+g.normal(0,.0008,(2*n,3))
    X_=fall('straw',P,f,rest,None,None,heap,[(0,0,1.,0.)],420,.0070,.0035,16,.98,.6,shear=.22,bend=.40,calm=120,F=np.concatenate([rest0,rest0+[0,0,.05]])); keep('straw',X_,f,np.concatenate([uv0,uv0+[0,Wd]]),nx=nx,ny=ny)
def rag2():
    """the duster of the woman who came every year: put down on the table, folded once"""
    rest,f,uv,nx,ny=sheet(.40,.30,.0075); g=np.random.default_rng(5); r=.0075; s=rest[:,1]; b=r*math.pi/2; yy=np.where(np.abs(s)<b,-r*np.cos(np.clip(s/r,-1.571,1.571)),np.abs(s)-b); zz=.016+r*np.where(np.abs(s)<b,np.sin(np.clip(s/r,-1.571,1.571)),np.sign(s)); X=np.stack([rest[:,0]*.90+.030*np.maximum(s,0)/.15,yy-.012*(s>0)*np.sin(rest[:,0]*13+1),zz+(.010+.022*(s>0))*(.5+.5*np.sin(rest[:,0]*29+1+4*np.abs(s))*np.sin(np.abs(s)*36+.6))],1)+g.normal(0,.0004,rest.shape)
    X=fall('rag',X,f,rest,None,None,NOTHING,[(0,0,1.,0.)],260,.0056,.0022,14,.97,.9,shear=.10,bend=.16,calm=110,F=X*[1,1,2.]); keep('rag',X,f,uv+[.2,.15],nx=nx,ny=ny)
def pillow(step=.006):
    """the straw sack as an obstacle, with the hollow where she lay"""
    q=np.load(OUT); v=q['straw.v']; n=len(v)//2; from scipy.interpolate import LinearNDInterpolator as LI; x,y,z=(np.arange(a,b+step,step) for a,b in((-.72,.72),(-.42,.42),(-.02,.26))); X,Y,Z=np.meshgrid(x,y,z,indexing='ij'); T=LI(v[:n,:2],v[:n,2],fill_value=-.05)(X[:,:,0],Y[:,:,0]); from scipy.ndimage import distance_transform_edt as edt,gaussian_filter as gf; occ=(Z<T[:,:,None])&(Z>=0); return gf(np.where(occ,-(edt(occ)-.5),edt(~occ)-.5)*step,.8),np.array([x[0],y[0],z[0]]),step
def tarp2():
    """over the crates at the end, pulled down in front by hand, the back stands up at the wall"""
    rest,f,uv,nx,ny=sheet(2.25,1.60,.0200); g=np.random.default_rng(3); X=rest.copy(); a=math.radians(3.); X[:,0]=rest[:,0]*math.cos(a)-rest[:,1]*math.sin(a)+.01; X[:,1]=rest[:,0]*math.sin(a)+rest[:,1]*math.cos(a)-.30; d=np.maximum(X[:,1]-.270,0); X[:,1]=np.minimum(X[:,1],.270)-.010*(1+np.sin(X[:,0]*11))*np.minimum(d*9,1); X[:,2]=.845+d+.010*np.sin(X[:,0]*6)*np.cos(X[:,1]*7)+g.normal(0,.0008,len(X))
    X=fall('tarp',X,f,rest,None,None,boxes([(c,(z[0]+.014,z[1]+.014,z[2]+.012),q) for c,z,q in CR],(-1.0,-.55,-.05),(1.0,.55,1.1),round_=.010),[(0,0,1.,0.),(0,-1.,0,-.30)],620,.0120,.006,16,.982,.45,shear=.16,bend=.55,calm=160); keep('tarp',X,f,uv,nx=nx,ny=ny)
def hang(name,W,H,step,tie,rn,pleats,seed,wall,a,b,h,n,slack=.0,bend=.30,flare=.075,near=.0085,steps=560):
    """hangs from its hook, tied at the neck, with a heap of letters inside that pulls it down"""
    X,rest,f,uv,nu,nv,jt=sackmesh(W,H,step,tie,rn,pleats,seed,flare); f=np.array([list(q)+[q[-1]]*(4-len(q)) for q in f]); g=np.random.default_rng(seed); zb=-(H-tie)+b*.92+slack; D,o,hs=filling(seed+40,a,b,h,n,hang=True); o=o+[0,0,zb-.008]; t=np.arange(nv)/(nv-1)*H; s=H-t; th=np.pi+np.pi*np.arange(nu)/(nu//2); Lb=b*1.12; top=zb+h
    k=np.clip((t-tie)/max(H-Lb-h-tie,.05),0,1); k=k*k*(3-2*k); A=np.where(t<tie,rn+(flare-rn)*np.clip((tie-t)/tie,0,1)**.8,rn+(max(a,W/np.pi*.86)*1.13-rn)*k); B_=np.where(t<tie,A,rn+(b*1.16-rn)*k); e=np.clip(1-s/(Lb*1.5),0,1); A=A*(1-e)+(W/2-.004)*e; B_=B_*np.sqrt(np.clip(1-e**2,0,1))+.0025; z=-(t-tie)*(zb-.012)/-(H-tie)
    ph=g.uniform(0,6.28,3); pl=np.cos(pleats*th+ph[0]+.7*np.sin(3*th+ph[1])); am=np.interp(t,[0,tie,tie+.10,tie+.28,H-Lb*1.6,H],[.42,.55,.36,.08,.03,0.]); R=1+am[:,None]*pl[None]; X=np.stack([A[:,None]*np.cos(th)[None]*R,B_[:,None]*np.sin(th)[None]*R,np.repeat(z[:,None],nu,1)],-1).reshape(-1,3)+g.normal(0,.0006,(nu*nv,3)); X=before(X,wall)
    pin=np.arange((jt-1)*nu,(jt+2)*nu); X=fall(name,X,f,rest,pin,None,(D,o,hs),[(0,-1.,0,-wall)],steps,near,.0035,16,.98,.5,shear=.2,bend=bend,calm=160,F=np.stack([rest[:,0],np.where(np.tile(np.arange(nu)>nu//2,nv),.05,0.),rest[:,2]],1)); keep(name,X,f,uv,nu=nu,nv=nv,jt=jt)
def skin_of(D,o,h):
    """the surface where D is zero as four-sided faces of even size (surface nets)"""
    s=D<0; n=D.shape; c=np.stack(np.meshgrid(*[np.arange(k-1) for k in n],indexing='ij'),-1).reshape(-1,3); K=np.array([(a,b,q) for a in(0,1) for b in(0,1) for q in(0,1)]); val=np.stack([D[c[:,0]+a,c[:,1]+b,c[:,2]+q] for a,b,q in K],1); act=(val<0).any(1)&(val>=0).any(1); c,val=c[act],val[act]; P=np.zeros((len(c),3)); m=np.zeros(len(c))
    for i in range(8):
        for j in range(i+1,8):
            if np.abs(K[i]-K[j]).sum()!=1: continue
            x=(val[:,i]<0)!=(val[:,j]<0); t=val[:,i]/(val[:,i]-val[:,j]+1e-12); P[x]+=(K[i]+(K[j]-K[i])*t[:,None])[x]; m[x]+=1
    V=o+h*(c+P/m[:,None]); I=-np.ones([k-1 for k in n],int); I[tuple(c.T)]=np.arange(len(c)); Q=[]
    for ax in range(3):
        a,b=(ax+1)%3,(ax+2)%3; g=np.argwhere(np.take(s,range(n[ax]-1),ax)!=np.take(s,range(1,n[ax]),ax)); g=g[(g[:,a]>0)&(g[:,b]>0)&(g[:,a]<n[a]-1)&(g[:,b]<n[b]-1)]; ea,eb=np.eye(3,dtype=int)[a],np.eye(3,dtype=int)[b]; q=np.stack([I[tuple((g-x).T)] for x in(0*ea,ea,ea+eb,eb)],1); fl=s[tuple(g.T)]; q[~fl]=q[~fl][:,::-1]; Q.append(q)
    return V,np.concatenate(Q)
def coat2():
    """a uniform coat, hangs from the loop of its collar: cut like a worn one (body, sleeves), then gravity folds it"""
    h=.0135; lo,hi=np.array([-.62,-.34,-1.20]),np.array([.62,.34,.12]); ax=[np.arange(l,q+h,h) for l,q in zip(lo,hi)]; P=np.stack(np.meshgrid(*ax,indexing='ij'),-1); x,y,z=P[...,0],P[...,1],P[...,2]
    Z=[-1.20,-1.12,-.95,-.70,-.45,-.28,-.14,-.07,-.03,.0,.045,.12]; rx=np.interp(z,Z,[.352,.345,.330,.300,.275,.268,.258,.232,.172,.105,.092,.085]); ry=np.interp(z,Z,[.225,.215,.200,.170,.150,.145,.130,.105,.090,.080,.075,.070]); body=(np.sqrt((x/rx)**2+(y/ry)**2)-1)*np.minimum(rx,ry)*1.0; D=body
    for q in(1,-1):
        t=np.linspace(0,1,40); A=np.array([q*.16,0,-.085]); B_=np.array([q*.335,0,-.105]); C=np.array([q*.455,-.035,-.70]); L=np.outer((1-t)**2,A)+np.outer(2*t*(1-t),B_)+np.outer(t*t,C); d=np.full(x.shape,9.)
        for i in range(39): a,b=L[i],L[i+1]; ab=b-a; u=np.clip(((P-a)@ab)/(ab@ab),0,1); r=np.interp((i+u)/39,[0,.35,1],[.108,.096,.076]); d=np.minimum(d,np.linalg.norm(P-a-u[...,None]*ab,axis=-1)-r)
        k=.045; e=np.clip(.5+.5*(d-D)/k,0,1); D=d*(1-e)+D*e-k*e*(1-e)
    v,f=skin_of(D,lo,h)
    for _ in range(4): S=np.zeros_like(v); c=np.zeros(len(v)); [(np.add.at(S,f[:,i],v[f[:,(i+1)%4]]),np.add.at(c,f[:,i],1),np.add.at(S,f[:,(i+1)%4],v[f[:,i]]),np.add.at(c,f[:,(i+1)%4],1)) for i in range(4)]; v=v*.4+.6*S/c[:,None]
    c=v[f].mean(1); fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); fn/=np.maximum(np.linalg.norm(fn,axis=1),1e-12)[:,None]; ar=np.abs(c[:,0]); cut=((ar>.35)&(c[:,2]<-.690))|(c[:,2]<-.945)|(c[:,2]>.036)|((np.abs(c[:,0]-.012)<h*.55)&(c[:,1]<0)&(c[:,2]<-.02)); f=f[~cut]; u=np.unique(f); ren=-np.ones(len(v),int); ren[u]=np.arange(len(u)); v,f=v[u],ren[f]; rest=v.copy(); g=np.random.default_rng(6)
    pin=np.nonzero((np.abs(rest[:,0])<.026)&(rest[:,1]>.045)&(rest[:,2]>-.012)&(rest[:,2]<.040))[0]; print('  coat',len(v),'points',len(f),'faces, held by',len(pin),flush=True); X=before(v+g.normal(0,.0008,v.shape),.115); F=rest.copy()
    X=fall('coat',X,f,rest,pin,None,NOTHING,[(0,-1.,0,-.115)],900,.0090,.0045,22,.985,.35,G=3.2,shear=.62,bend=.62,calm=160,F=F); keep('coat',X,f,np.stack([np.arctan2(rest[:,0],-rest[:,1])*.20,rest[:,2]],1),rest=rest.astype(np.float32))
OWN=dict(straw=straw2,rag=rag2,stand=lambda:full('stand',4,.166,.146,.435,30,(.10,-.05)),stand2=lambda:full('stand2',8,.172,.156,.300,20,(-.13,-.10),turn=.4),blanket=blanket2,tarp=tarp2,coat=coat2,sack1=lambda:hang('sack1',.56,.90,.0140,.095,.030,13,1,.100,.140,.082,.36,14),sack2=lambda:hang('sack2',.56,.90,.0140,.095,.030,11,2,.100,.150,.084,.46,18),bag=lambda:hang('bag',.40,.56,.0110,.075,.026,9,3,.096,.108,.070,.225,9,bend=.72,flare=.060,near=.0080))
def save(n): old=dict(np.load(OUT)) if os.path.exists(OUT) else {}; old={k:x for k,x in old.items() if not k.startswith(n+'.')}; old.update({n+'.'+k:np.asarray(x) for k,x in R_[n].items()}); np.savez_compressed(OUT[:-4]+'_new%d.npz'%os.getpid(),**old); os.replace(OUT[:-4]+'_new%d.npz'%os.getpid(),OUT); print('kept',n,flush=True)
if __name__=='__main__':
    os.makedirs(B+'geo',exist_ok=True)
    for n in sys.argv[1:] or list(OWN): OWN[n](); save(n)
