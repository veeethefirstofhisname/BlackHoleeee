"""dresses what fell into its folds in st_mail_cloth.py: sacks with cords and print, the leather bag with strap, seal and tag, the coat with buttons and pockets, blanket, straw sack, tarpaulin, duster"""
from st_mail_little import *
_C=None
def piece(n):
    global _C
    if _C is None: q=np.load(B+'geo/st_mail_cloth.npz'); _C={k:q[k] for k in q.files}
    return {k[len(n)+1:]:x for k,x in _C.items() if k.startswith(n+'.')}
def has(n): return bool(piece(n))
WALL=np.array([[1,0,0],[0,0,1],[0,-1,0]],float)                                           # from the axes of the simulation (z up, y to the wall) to those of a wall (y up, z to the room)
def normals(v,q):
    a,b,c,d=(v[q[:,i]] for i in range(4)); n=np.cross(c-a,d-b); N=np.zeros_like(v); [np.add.at(N,q[:,i],n) for i in range(4)]; return unit(N)
def finer(v,q,uv):
    """one step rounder (Catmull Clark), uv per corner"""
    n=len(v); F=v[q].mean(1); e=np.stack([np.sort(np.stack([q[:,k],q[:,(k+1)%4]],1),1) for k in range(4)],1); E,inv,cnt=np.unique(e.reshape(-1,2),axis=0,return_inverse=True,return_counts=True); inv=inv.reshape(-1,4); mid=(v[E[:,0]]+v[E[:,1]])/2; S=np.zeros((len(E),3)); np.add.at(S,inv.ravel(),np.repeat(F,4,0)); ep=np.where((cnt==2)[:,None],(mid*2+S)/4,mid)
    val=np.zeros(n); Q=np.zeros((n,3)); np.add.at(val,q.ravel(),1); np.add.at(Q,q.ravel(),np.repeat(F,4,0)); R=np.zeros((n,3)); ne=np.zeros(n); [(np.add.at(R,E[:,k],mid),np.add.at(ne,E[:,k],1)) for k in(0,1)]; bd=np.zeros(n,bool); bd[E[cnt!=2].ravel()]=True; nn=np.maximum(val,1)[:,None]; vi=(Q/nn+2*R/np.maximum(ne,1)[:,None]+(nn-3)*v)/nn; B_=np.zeros((n,3)); nb=np.zeros(n); o=cnt!=2; [(np.add.at(B_,E[o,k],mid[o]),np.add.at(nb,E[o,k],1)) for k in(0,1)]; vb=np.where((nb==2)[:,None],(B_+6*v)/8,v); vn=np.where(bd[:,None],vb,vi)
    V=np.concatenate([vn,ep,F]); a=n; b=n+len(E); fi=np.arange(len(q)); f=np.concatenate([np.stack([q[:,k],a+inv[:,k],b+fi,a+inv[:,(k+3)%4]],1) for k in range(4)]); um=uv.mean(1); ue=[(uv[:,k]+uv[:,(k+1)%4])/2 for k in range(4)]; U=np.concatenate([np.stack([uv[:,k],ue[k],um,ue[(k+3)%4]],1) for k in range(4)]); return V,f,U,np.tile(fi,4)
def wear(v,q,n,gain=1.,k=2):
    """.5 flat, more on ridges, less in folds"""
    e=np.concatenate([q[:,[0,1]],q[:,[1,2]],q[:,[2,3]],q[:,[3,0]]]); e=e[e[:,0]!=e[:,1]]; S=np.zeros_like(v); c=np.zeros(len(v)); [(np.add.at(S,e[:,i],v[e[:,1-i]]),np.add.at(c,e[:,i],1)) for i in(0,1)]; L=S/np.maximum(c,1)[:,None]-v; h=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1).mean(); x=-(L*n).sum(1)/h
    for _ in range(k): S=np.zeros(len(v)); [np.add.at(S,e[:,i],x[e[:,1-i]]) for i in(0,1)]; x=.4*x+.6*S/np.maximum(c,1)
    return np.clip(.5+x*2.6*gain,.10,.92)
def soft(K,name,m,sub=1,flip=False,period=None,tcf=None,w=0.,gain=1.,mats=None,a=.5,uvs=1.,shape=None):
    """a piece as it lies, in the axes of its simulation. period: length after which u starts again (sewn tubes); tcf(u,v): place on the printed picture; mats(uv of the faces): a material for every face"""
    P=piece(name); v,q,uv=P['v'].astype(float),P['f'].astype(int),P['uv'].astype(float); v=v if shape is None else shape(v); U=uv[q]
    if period: u=U[...,0]; u=np.where((u.max(1)-u.min(1)>period/2)[:,None]&(u<period/2),u+period,u); U=np.stack([u,U[...,1]],-1)
    M=np.full(len(q),m) if mats is None else mats(U.mean(1))
    for _ in range(sub): v,q,U,i=finer(v,q,U); M=M[i]
    if flip: q=q[:,::-1]; U=U[:,::-1]
    n=normals(v,q); c=wear(v,q,n,gain); w=w(v) if callable(w) else w; tc=None if tcf is None else tcf(U.reshape(-1,2)).reshape(-1,4,3); K.add(v,q,n,U*uvs,M,a,c,w,tc); return v,q,n,P
def front(v,x,z,r=.022):
    """the point of a sack that is nearest to the room at x,z"""
    d=np.hypot(v[:,0]-x,v[:,2]-z); i=np.nonzero(d<r)[0]; i=i if len(i) else np.argsort(d)[:6]; return v[i[np.argmin(v[i,1])]]
def sackprint(i,W,H,w=.37,cy=.52):
    r=pic.R['sack%d'%i]; h=w*(r[3]-r[1])/(r[2]-r[0])
    def f(p): u=np.clip((p[:,0]-W/2)/w+.5,0,1); on=p[:,0]<W+.01; k=np.clip((cy-p[:,1])/h+.5,0,1); return np.stack([np.where(on,r[0]+u*(r[2]-r[0]),r[2]),r[1]+k*(r[3]-r[1]),0*u],1)
    return f
def cord(K,P,rows=(0,),turns=4,r=.0026,m=None,wide=.016):
    """a cord wound around the neck, its ends hang down"""
    v=P['v']; nu,jt=int(P['nu']),int(P['jt']); ring_=v[jt*nu:(jt+1)*nu].astype(float); c=ring_.mean(0); d=np.linalg.norm((ring_-c)[:,:2],axis=1).max()+r; t=np.linspace(0,1,turns*22); a=t*turns*2*np.pi; m=I.strap if m is None else m
    K.tube(np.stack([c[0]+d*np.cos(a),c[1]+d*np.sin(a),c[2]-wide/2+wide*t],1),r,8,m); s=c+[0,-d-r,0]
    for q,l in((1,.105),(-1,.085)): K.tube(curve([s,s+[q*.012,-.012,-.004],s+[q*.020,-.022,-l*.45],s+[q*.016+.01,-.030,-l]],16),r*.9,7,m)
    K.lathe(s+[.007,-.006,0],(1,.2,.1),[(-.012,0),(-.010,.0055),(0,.0068),(.010,.0055),(.012,0)],14,m,.002); return c,d
def sacks(K):
    for n,y,q in(('sack1',-3.00,0),('sack2',-2.53,1)):
        if not has(n): continue
        R,t=W('R',y,2.128,.106); P=piece(n); K.push(R@WALL,t); v,_,_,P=soft(K,n,I.canvas,1,True,1.12,sackprint(q,.56,.90)); c,d=cord(K,P); K.tube(curve([c+[0,d*.6,.006],c+[.012,d+.012,.022],c+[0,d+.020,.034],c+[-.012,d+.012,.022],c+[0,d*.6,.006]],24),.0030,7,I.strap); tag(K,v,.045,-.13,'label41' if q else 'label0'); K.pop()
    for n,x,y,yaw,q in(('stand',-.985,-5.12,96,2),('stand2',-.60,-5.33,140,3)):
        if not has(n): continue
        K.push(rz(yaw),(x,y,FL+.001)); v,_,_,P=soft(K,n,I.canvas,1,True,1.12,sackprint(q,.56,.90)); tied(K,P); K.pop()
def tied(K,P,r=.0026,turns=4):
    """the cord follows the neck wherever it lies, pulled tight around it"""
    from scipy.spatial import ConvexHull; v=P['v'].astype(float); nu,jt=int(P['nu']),int(P['jt']); L=[]
    for k in range(turns):
        q=jt-1+2*k/(turns-1); i=int(min(q,jt)); f=q-i; rg=v[i*nu:(i+1)*nu]*(1-f)+v[(i+1)*nu:(i+2)*nu]*f; c=rg.mean(0); A=v[(jt-2)*nu:(jt-1)*nu].mean(0); B_=v[(jt+2)*nu:(jt+3)*nu].mean(0); F=frame(unit(A-B_)); p=(rg-c)@F; h=p[ConvexHull(p[:,:2]).vertices,:2]; d=np.linalg.norm(np.roll(h,-1,0)-h,axis=1); s=np.r_[0,np.cumsum(d)]; t=np.linspace(0,s[-1],25)[:-1]; H=np.stack([np.interp(t,s,np.r_[h[:,j],h[0,j]]) for j in(0,1)],1)
        for _ in range(2): H=(H*2+np.roll(H,1,0)+np.roll(H,-1,0))/4
        H*=1+(r*1.1)/np.linalg.norm(H,axis=1).mean(); a0=np.argmin(np.arctan2(H[:,1],H[:,0])); H=np.roll(H,-a0,0); L.append(c+np.c_[H,np.zeros(len(H))]@F.T+(0 if k==0 else 0)*F[:,2])
    Q=np.concatenate(L); K.tube(Q,r,8,I.strap); e=Q[-1]; o=unit((e-v[jt*nu:(jt+1)*nu].mean(0))*[1,1,.2]); g=np.random.default_rng(int(abs(e[0])*1e5)%997)
    for l in(.13,.10): p=[e]; [p.append(p[-1]+o*.016*(1-i/9)+np.array([g.normal(0,.006),g.normal(0,.006),-.016])) for i in range(int(l/.018))]; K.tube(curve(np.array(p),30),r*.9,7,I.strap)
def tag(K,v,x,z,name,w=.092,cordto=(0,-.035,-.012)):
    """a paper tag on a string, lies flat on the belly of the sack"""
    r=pic.R[name]; asp=(r[3]-r[1])/(r[2]-r[0]); h=max(w*asp,.03) if name!='tag' else w*asp; ca,sa=math.cos(math.radians(-9)),math.sin(math.radians(-9)); q=np.array([(i*(w/2+.004),j*(h/2+.004)) for i in(-1,-.5,0,.5,1) for j in(-1,0,1)]); xz=np.stack([x+q[:,0]*ca-q[:,1]*sa,z+q[:,0]*sa+q[:,1]*ca],1); y=np.array([front(v,a,b,.012)[1] for a,b in xz]); k=np.linalg.lstsq(np.c_[xz-[x,z],np.ones(len(xz))],y,rcond=None)[0]; k[:2]=np.clip(k[:2],-.45,.45); y0=(y-(xz-[x,z])@k[:2]).min()-.0022
    X=unit(np.array([ca,ca*k[0]+sa*k[1],sa])); n=unit(np.array([k[0],-1.,k[1]])); Y=np.cross(n,X); p=np.array([x,y0,z]); M=np.stack([X,Y,n],1); K.push(M,p); K.box((0,0,0),(w+.010,h+.010,.0012),r=.0005,m=I.kraft); slip(K,name,w,h,.0009); K.lathe((-w/2-.0005,h/2-.002,.0006),(0,0,1),[(0,.0035),(.0006,.0032),(.0006,.0015)],12,I.brass); K.pop(); e=p+M@np.array([-w/2-.0005,h/2-.002,.0016]); K.tube(curve([cordto,(x*.35+e[0]*.15,min(cordto[1],e[1])-.012,z*.45),e],16),.0010,6,I.strap)
def mailbag(K):
    """the bag with the 24 letters: leather, strap, lead seal, tag. Zero point where the hook holds it; z up, y to the wall"""
    if not has('bag'): return
    v,_,_,P=soft(K,'bag',I.leather,1,True,.80,w=.25); nu,jt=int(P['nu']),int(P['jt']); rg=P['v'][jt*nu:(jt+1)*nu].astype(float); c=rg.mean(0); d=np.linalg.norm((rg-c)[:,:2],axis=1).max()+.0022; a=np.linspace(0,2*np.pi,41)[:-1]; K.sweep(rect(.024,.0040,.0014),np.stack([c[0]+d*np.cos(a),c[1]+d*np.sin(a),np.full(40,c[2])],1),np.stack([np.cos(a),np.sin(a),0*a],1),m=I.leather,close=True,cap=None)
    s=c+[0,-d-.003,0]; K.push(np.linalg.inv(WALL),s); K.tube(np.c_[rrect(-.013,-.016,.013,.016,.004,4),np.zeros(16)],.0021,8,I.brass,close=True,w=.4); K.rod((-.0015,-.015,.001),(-.0015,.013,.003),.0015,8,I.brass); K.pop(); Q=curve([s+[.010,.002,0],s+[.040,-.007,-.006],s+[.062,-.010,-.045],s+[.070,-.016,-.115]],24); K.sweep(rect(.021,.0036,.0012),Q,(0,-1,.1),m=I.leather); [K.lathe(Q[i]+unit(np.array([0,-1,.1]))*.0018,(0,-1,.1),[(0,.0018),(.0002,.0)],10,I.coal) for i in(13,16,19,22)]
    # loop to the hook, seal of lead on its wire, tag
    K.sweep(rect(.018,.0038,.0012),curve([c+[0,d*.7,-.004],c+[0,d+.010,.016],c+[0,d+.014,.040],c+[0,d+.004,.050],c+[0,d-.008,.036],c+[0,d-.010,.010]],24),(0,1,.2),m=I.leather)
    w=curve([s+[-.012,.002,-.006],s+[-.030,-.012,-.030],s+[-.036,-.018,-.066]],12); K.tube(w,.0009,6,I.steel); K.tube(w+[.004,0,0],.0009,6,I.steel); q=w[-1]+[.002,-.001,-.006]; K.lathe(q-[0,.0035,0],(0,1,0),[(0,0),(.0,.0085),(.0010,.0100),(.0060,.0100),(.0070,.0085),(.0070,0)],24,I.lead,.0008); K.push(np.linalg.inv(WALL),q-[0,.0036,0]); text(K,'55',.0052,E3,np.array([0,-.0026,0]),I.coal,off=.0002); K.pop(); tag(K,v,.035,-.185,'tag',.112,tuple(s+[.006,-.004,-.006]))
def patch(K,v,q,n,sel,off,m,uv=None):
    """a second layer on some faces: pocket flap, cuff, collar patch"""
    f=q[sel]; u,i=np.unique(f,return_inverse=True); i=i.reshape(-1,4); p=v[u]+n[u]*off; e=np.stack([i,np.roll(i,-1,1)],-1).reshape(-1,2); s=np.sort(e,1); _,inv,cnt=np.unique(s,axis=0,return_inverse=True,return_counts=True); b=e[cnt[inv.ravel()]==1]; k=len(u); N=np.bincount(b.ravel(),minlength=k); m_=N>0
    for _ in range(12): s=np.zeros_like(p); np.add.at(s,b[:,0],p[b[:,1]]); np.add.at(s,b[:,1],p[b[:,0]]); p[m_]+=.5*(s[m_]/N[m_,None]-p[m_])      # the rim runs smoothly, not along the net
    K.add(p,i,n[u],(v[u][:,[0,2]] if uv is None else uv[u])[i],m,.5,np.where(np.isin(np.arange(k),b.ravel()),.75,.5)); K.add(np.concatenate([p,v[u]-n[u]*.001]),np.stack([b[:,0],k+b[:,0],k+b[:,1],b[:,1]],1),None,None,m,.5,.7)
def offwall(v):
    """the coat was folded in front of a flat wall: here the rail of the panelling holds its back a little away"""
    d=.115-v[:,1]; p=np.where(v[:,2]<-.705,.031,np.maximum(.031-(v[:,2]+.705)*.045,.006)); return np.stack([v[:,0],np.where(d<.15,.115-(p+(d-.002)*(.15-p)/.148),v[:,1]),v[:,2]],1)
def hemline(v,q,r,z=-.80):
    """the lower edge of the coat without the small teeth of its net"""
    e=np.sort(np.concatenate([q[:,[0,1]],q[:,[1,2]],q[:,[2,3]],q[:,[3,0]]]),1); E,c=np.unique(e[e[:,0]!=e[:,1]],axis=0,return_counts=True); B=E[c==1]; B=B[(r[B,2]<z).all(1)]; on=np.zeros(len(v),bool); on[B.ravel()]=True; v=v.copy(); ring=on.copy()
    def relax(E,who,w):
        s=np.zeros_like(v); n=np.zeros(len(v))
        for i,j in((0,1),(1,0)): np.add.at(s,E[:,i],v[E[:,j]]); np.add.at(n,E[:,i],1)
        k=who&(n>1); v[k]+=w*(s[k]/n[k,None]-v[k])
    for _ in range(16): relax(B,on,.5)
    for _ in range(5): ring[E[ring[E].any(1)].ravel()]=True
    for _ in range(14): relax(E,ring&~on,.5)
    return v
def coat(K):
    if not has('coat'): return
    P=piece('coat'); P=dict(P,v=offwall(hemline(P['v'].astype(float),P['f'].astype(int),P['rest'])));  v,q,uv,r=P['v'].astype(float),P['f'].astype(int),P['uv'].astype(float),P['rest'].astype(float); U=uv[q]; U=np.stack([np.where((U[...,0].max(1)-U[...,0].min(1)>.6)[:,None]&(U[...,0]<0),U[...,0]+1.2566,U[...,0]),U[...,1]],-1); X=np.concatenate([v,r],1); a,b,_,i=finer(X[:,:3],q,U); r2,_,U2,_=finer(X[:,3:],q,U); V,Q=a,b; n=normals(V,Q); cr=r2[Q].mean(1); out=np.sign((normals(r2,Q)*(r2*[1,1,0])).sum(1).mean()); Q2=Q if out>0 else Q[:,::-1]; U2=U2 if out>0 else U2[:,::-1]; n=n*out
    K.add(V,Q2,n,U2,I.wool,.5,wear(V,Q2,n,1.2),0.); x,y,z=cr.T; fr=(y<0); g=lambda s:Q2[s]
    for s in(1,-1): patch(K,V,Q2,n,fr&(np.abs(x-s*.165)<.070)&(z>-.735)&(z<-.672)&(np.abs(x)<.30),.0022,I.wool)
    patch(K,V,Q2,n,fr&(np.abs(x-.115)<.050)&(z>-.330)&(z<-.288),.0022,I.wool); patch(K,V,Q2,n,(np.abs(x)>.355)&(z>-.60)&(z<-.578)&(np.abs(y)<.2),.0016,I.goldb);
    collar(K,v,q,r); btn=MK(9); btn.lathe((0,0,0),(0,0,1),[(0,.0085),(.0012,.0108),(.0030,.0110),(.0052,.0085),(.0062,.0045),(.0066,0)],22,0,.0008); F_=np.nonzero(r2[:,1]<0)[0]; T=[(s*.058+.012,-.20-.135*k) for s in(1,-1) for k in range(5)]+[(s*.165,-.71) for s in(1,-1)]+[(.115,-.313)]; I_=[F_[np.argmin((r2[F_,0]-a)**2+(r2[F_,2]-b)**2)] for a,b in T]; K.many(V[I_]+n[I_]*.0014,n[I_],btn,m=I.brass,w=.4)
def collar(K,v,q,r):
    """stands up around the neck and falls over on the shoulders, open in front"""
    e=np.sort(np.concatenate([q[:,[0,1]],q[:,[1,2]],q[:,[2,3]],q[:,[3,0]]]),1); e=e[e[:,0]!=e[:,1]]; E,c=np.unique(e,axis=0,return_counts=True); b=np.unique(E[c==1]); b=b[(r[b,2]>.012)&(np.hypot(r[b,0],r[b,1])<.16)]; th=np.arctan2(r[b,0],-r[b,1]); k=np.arange(-4,5); A=np.exp(1j*th[:,None]*k); co=np.linalg.lstsq(A,v[b].astype(complex),rcond=None)[0]; t=np.linspace(.09,2*np.pi-.09,72); P=(np.exp(1j*t[:,None]*k)@co).real; P[:,2]=np.maximum(P[:,2],np.percentile(v[b][:,2],20)-.004)
    ctr=P.mean(0); T=np.gradient(P,axis=0); o=unit(np.cross(T,[0,0,1.])*[1,1,0]); o*=np.sign((o*(P-ctr)).sum(1).mean()); f=np.exp(-(np.minimum(t,2*np.pi-t)/.42)**2); from scipy.spatial import cKDTree; tr=cKDTree(v[:,:2]); g=np.random.default_rng(8); wav=.0018*np.sin(t*5+1)+.0012*np.sin(t*11)
    prof=[(.000,-.010),(.0022,.012),(.0035,.030),(.0075,.0385),(.0150,.0400),(.0225,.0350),(.0310,.0190),(.0400,.0040),(.0480,-.0080)]; X=[]
    for i,(a,z) in enumerate(prof):
        w=a*(1+.45*f*(i>5)); p=P+o*(w+wav*(i>4))[:,None]+np.array([0,0,1.])*(z-.012*f*(i>6))[:,None]
        if i>4: j=tr.query_ball_point(p[:,:2],.014); top=np.array([max([v[n,2] for n in l if v[n,2]<p_[2]+.03 and v[n,2]>ctr[2]-.25],default=-9) for l,p_ in zip(j,p)]); p[:,2]=np.maximum(p[:,2],top+.0045)
        X.append(p)
    X=np.array(X); from scipy.interpolate import RectBivariateSpline as RB; m0=X.shape[1]; sp=[RB(np.arange(9.),np.arange(float(m0)),X[...,k_],kx=3,ky=3,s=9*m0*1.0e-7) for k_ in range(3)]; at_=lambda a,b:np.stack([q_(a,b) for q_ in sp],-1); P=at_([0],np.linspace(0,m0-1,2*m0-1))[0]; X=at_(np.linspace(0,8,17),np.linspace(0,m0-1,2*m0-1))
    d=np.gradient(X,axis=0); n=unit(np.cross(d,np.gradient(X,axis=1))); n*=np.sign((n[4]*[0,0,1.]).sum(-1).mean()); th_=.0021; uv=np.stack(np.meshgrid(np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))],np.interp(np.linspace(0,8,17),range(9),np.r_[0,np.cumsum([.022,.018,.009,.008,.009,.018,.017,.014])])),-1); c=np.full(X.shape[:2],.5); c[8:11]=.70; c[-1]=.85; c[:4]=.35
    for s_,fl in((1,False),(-1,True)): S=X+n*th_*s_; m=normals_grid(S)*(1); fl2=((m*n).sum(-1).mean()*s_<0); K.grid(S,uv,I.wool,.5,c,flip=fl2)
    for i in(0,-1): S=np.stack([X[i]+n[i]*th_,X[i]-n[i]*th_]); K.grid(S,None,I.wool,.5,.8)
    for i in(0,-1): S=np.stack([X[:,i]+n[:,i]*th_,X[:,i]-n[:,i]*th_]); K.grid(S,None,I.wool,.5,.8)
    # a small patch of red cloth with gold braid at both points
    ff=((normals_grid(X)[8]*n[8]).sum(-1).mean()<0); nr=lambda a,b:unit(np.cross(np.gradient(at_(a,b),axis=0),np.gradient(at_(a,b),axis=1))); sg=np.sign((nr(np.linspace(0,8,17),np.linspace(0,m0-1,2*m0-1))*n).sum())
    def cut(a,b,k,up): K.grid(at_(a,b)+nr(a,b)*sg*(th_+up),None,k,.5,.6,flip=ff)
    for e in(0,1): z=(lambda lo,hi,k:np.linspace(lo,hi,k) if e==0 else np.linspace(m0-1-hi,m0-1-lo,k)); cut(np.linspace(5.9,7.55,9),z(1.0,4.2,13),I.red,.0010); [cut(np.linspace(a,b,3),z(1.0,4.2,13),I.goldb,.0017) for a,b in((5.95,6.12),(7.33,7.50))]; cut(np.linspace(5.95,7.50,9),z(3.98,4.2,3),I.goldb,.0017); cut(np.linspace(5.95,7.50,9),z(1.0,1.22,3),I.goldb,.0017)
def normals_grid(S): return unit(np.cross(np.gradient(S,axis=1),np.gradient(S,axis=0)))
def cap(K,p,R):
    """the cap of the service: band, soft top, visor of lacquer, horn of brass"""
    K.push(R,p); a=np.linspace(0,2*np.pi,61); el=lambda q:1/np.sqrt((np.cos(q)/1.10)**2+(np.sin(q)/.93)**2); prof=[(.0,.086,.0),(.004,.0885,.0),(.044,.0885,.0),(.050,.092,.0),(.064,.112,.004),(.078,.121,.007),(.086,.118,.008),(.092,.095,.004),(.093,.05,-.002),(.091,.0,-.004)]; X=np.array([[(r*el(q)*math.cos(q),r*el(q)*math.sin(q),z+tl*math.cos(q*1.)*1.4+.0016*math.sin(q*7+z*40)*(z>.05)) for q in a] for z,r,tl in prof]); K.grid(X[:3],None,I.wool,.45,.5); K.grid(X[2:],None,I.wool,.5,np.repeat(np.array([[.3],[.4],[.6],[.85],[.7],[.5],[.5],[.5]]),61,1)); K.grid(X[:3][::-1]*[.97,.97,1],None,I.coal,.5,.4)
    for z in(.0065,.0415): K.tube(np.array([(.0893*el(q)*math.cos(q),.0893*el(q)*math.sin(q),z) for q in a[:-1]]),.0013,6,I.goldb,close=True)
    b=1.02*np.sin(np.linspace(-np.pi/2,np.pi/2,41)); tip=lambda q:max(1-(abs(q)/1.02)**2.6,0)**.62; V=np.array([[((.088+s*.052*tip(q))*el(q)*math.cos(q),(.088+s*.034*tip(q))*el(q)*math.sin(q),.006-(.030*s*math.cos(q)**.5+.004*s*s)*tip(q)) for q in b] for s in np.linspace(0,1,6)]); K.grid(V,None,I.lacq,.5,np.repeat(np.linspace(.3,.62,6)[:,None],41,1),flip=True); K.grid(V[::-1]-[0,0,.0016],None,I.lacq,.5,.4,flip=True); K.tube(V[-1]-[0,0,.0008],.0016,6,I.lacq)
    e=.0915*el(0.); K.tube(np.array([(e+.002*math.cos(q),.0105*math.cos(q),.0245+.0085*math.sin(q)) for q in np.linspace(.6,5.7,22)]),np.linspace(.0012,.0024,22),8,I.brass,w=.5); K.tube(np.array([(.0905*el(q)*math.cos(q),.0905*el(q)*math.sin(q),.010+.004*math.cos(q*3)) for q in np.linspace(-.95,.95,24)]),.0019,8,I.goldb); K.pop()
def bed(K):
    """the straw sack beside the stove and the blanket, as she left them"""
    R=rz(90); o=np.array([-.865,.755,FL+.002]);
    if has('straw'): K.push(R,o); soft(K,'straw',I.tick,1,False); K.pop()
    if has('blanket'):
        K.push(R,o); v,q,n,P=soft(K,'blanket',I.blanket,1,False,mats=lambda U:np.where((np.abs(np.abs(U[:,0])-.60)<.030),I.strap,I.blanket)); hem(K,P,I.blanket,.0026); K.pop()
def hem(K,P,m,r):
    v=P['v'].astype(float); nx,ny=int(P['nx']),int(P['ny']); i=np.arange(nx*ny).reshape(ny,nx); L=np.concatenate([i[0,:-1],i[:-1,-1],i[-1,:0:-1],i[:0:-1,0]]); K.tube(v[L],r,6,m,close=True); return L
def cover(K):
    """the tarpaulin over the crates at the end of the carriage"""
    if not has('tarp'): return
    K.push(rz(180),(.15,-6.089,FL)); v,q,n,P=soft(K,'tarp',I.tarp,1,False); L=hem(K,P,I.tarp,.0030); v0=P['v'].astype(float); N=normals(v0,P['f'].astype(int)); nx,ny=int(P['nx']),int(P['ny']); I0=np.arange(nx*ny).reshape(ny,nx); E=[I0[2,j] for j in range(3,nx-2,17)]+[I0[ny-3,j] for j in range(3,nx-2,17)]+[I0[j,2] for j in range(14,ny-6,17)]+[I0[j,nx-3] for j in range(14,ny-6,17)]; ring_=MK(8); ring_.lathe((0,0,0),(0,0,1),[(.0,.0125),(.0022,.0105),(.0022,.0070),(.0,.0062)],20,0,.0006); K.many(v0[E]+N[E]*.0010,N[E],ring_,m=I.brass); K.many(v0[E]+N[E]*.0007,N[E],dot(),m=I.coal); K.pop()
def dot(): k=MK(8); k.lathe((0,0,0),(0,0,1),[(0,0),(.0001,.0066)],14); return k
def cloths(K):
    """everything soft in the carriage"""
    sacks(K); bed(K); cover(K)
    if has('rag'): K.push(rz(78),(-.775,-.800,1.8505)); v,q,n,P=soft(K,'rag',I.rag,1,False,w=.7); hem(K,P,I.rag,.0012); K.pop()
    R,t=W('L',2.935,2.692,.115); K.push(R@WALL,t); coat(K); K.pop(); cap(K,(-XI+.086,3.275,2.655),rot((0,1,0),68)@rz(4))
    # an empty bag folded under the table, a towel on its nail
    g=np.random.default_rng(22)
    for i in range(5): z=FL+.219+.0135*i; X,Y=np.meshgrid(np.linspace(-1,1,25),np.linspace(-1,1,17)); w=.0022*np.sin(X*5+i)*np.cos(Y*4+i*1.7)+.003*np.exp(-((X-.1*i)/.2)**2); s=np.stack([(-.94+.005*g.normal())+Y*(.215-.004*i),-1.25+X*(.27-.006*i)+.008*g.normal(),z+w+.0115*(1-np.maximum(np.abs(X)**8,np.abs(Y)**8))],-1); K.grid(s,None,I.canvas,None,np.where(np.maximum(np.abs(X),np.abs(Y))>.95,.75,.5),0.,flip=True,tc=np.full((*X.shape,3),.0015)); K.grid(np.stack([s[...,0],s[...,1],np.full(X.shape,z+.0005)],-1),None,I.canvas,None,.3,0.,flip=False,tc=np.full((*X.shape,3),.0015))
