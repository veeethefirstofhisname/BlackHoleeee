"""the viaduct, laid stone by stone (arrays only)"""
from terrain import *; g=np.random.default_rng(4)
WT=2.12; PITCH=L_ARC/SPANS; RI=(PITCH-3.45)/2; ZC=RZ-2.25; ZS=ZC-RI; RING=.92     # half width, arch pitch, inner radius, crown, spring line, ring depth
ZTOP=RZ-.98                                                                       # underside of the coping
def at(s,n,z):
    """s along the line, n towards the centre of the curve (valley side facing the camera), z height"""
    a=np.radians(TH_P)+np.asarray(s)/R; r=R-np.asarray(n); return np.stack(np.broadcast_arrays(CC[0]+r*np.cos(a),CC[1]+r*np.sin(a),z),-1)
def nin(s): a=np.radians(TH_P)+np.asarray(s)/R; return np.stack([-np.cos(a),-np.sin(a),np.zeros(np.shape(a))],-1)
def tan(s): a=np.radians(TH_P)+np.asarray(s)/R; return np.stack([-np.sin(a),np.cos(a),np.zeros(np.shape(a))],-1)
V=[];F=[];SID=[];CORE_V=[];CORE_F=[];TONE=[];LOC=[];nv=[0,0,0]
def emit(fun,uv4,nu,nv_,corner=None,boss=.045,gap=.011,tone=0.,zone=0):
    """one stone: uv4 = param corners (u0v0,u1v0,u1v1,u0v1); fun(u,v)->(p,n); corner = u of an edge inside the stone"""
    (a0,b0),(a1,b1),(a2,b2),(a3,b3)=uv4; wu=abs(a1-a0); wv=abs(b3-b0) or .4
    # two rows close to the rims keep the edges crisp, like a chiselled margin
    def rim(n,w): e1,e2=min(.022/w,.12),min(.060/w,.28); return np.r_[0,e1,np.linspace(e2,1-e2,n-4),1-e1,1]
    p=rim(nu,wu); q=rim(nv_,wv)
    if corner is not None:
        c=(corner-min(a0,a3))/max(max(a1,a2)-min(a0,a3),1e-6); j=int(np.clip(np.argmin(np.abs(p-c)),1,nu-2)); p=np.where(np.arange(nu)<=j,p/p[j]*c,c+(p-p[j])/(1-p[j])*(1-c))
    P,Q=np.meshgrid(p,q); pp=np.clip(P,gap/wu,1-gap/wu); qq=np.clip(Q,gap/wv,1-gap/wv)
    U=(a0*(1-pp)+a1*pp)*(1-qq)+(a3*(1-pp)+a2*pp)*qq; W=(b0*(1-pp)+b1*pp)*(1-qq)+(b3*(1-pp)+b2*pp)*qq
    X,N=fun(U,W); e=np.minimum(np.minimum(P,1-P)*wu,np.minimum(Q,1-Q)*wv); pil=np.clip(e/.030,0,1); pil=pil*(2-pil)
    out=g.uniform(0,.022); tl=g.normal(0,.010,2); d=-.030+pil*(.030+out+(tl[0]*(P-.5)+tl[1]*(Q-.5))*2+boss*g.uniform(.25,1.1)*np.clip(e/.09,0,1)**.55)
    LOC.append((len(V),pil,X)); X=X+N*d[...,None]; n=nu*nv_
    i=np.arange((nv_-1)*(nu-1)); r,c=divmod(i,nu-1); f0=r*nu+c; fs=[np.stack([f0,f0+1,f0+nu+1,f0+nu],1)]
    ring=np.r_[np.arange(nu),np.arange(1,nv_)*nu+nu-1,(nv_-1)*nu+np.arange(nu-2,-1,-1),np.arange(nv_-2,0,-1)*nu]; bk=(X-N*(.07+d[...,None])).reshape(-1,3)[ring]; m=len(ring); k=np.arange(m); fs.append(np.stack([ring[k],n+k,n+(k+1)%m,ring[(k+1)%m]],1))
    vv=np.concatenate([X.reshape(-1,3),bk]); V.append(vv); F.append(np.concatenate(fs)+nv[0]); nv[0]+=len(vv); SID.append(np.full(len(vv),nv[2])); TONE.append(np.full(len(vv),tone)); nv[2]+=1
    # mortar bed behind it
    cu=[a0,a1,a2,a3]; cw=[b0,b1,b2,b3]
    if corner is not None: U=np.array([[a0,corner,a1],[a3,corner,a2]]); W=np.array([[b0,b0,b1],[b3,b3,b2]])
    else: U=np.array([[a0,a1],[a3,a2]]); W=np.array([[b0,b1],[b3,b2]])
    X,N=fun(U,W); X=(X-N*.026).reshape(-1,3); w=U.shape[1]; CORE_V.append(X); CORE_F.append(np.array([[j,j+1,j+1+w,j+w] for j in range(w-1)])+nv[1]); nv[1]+=len(X)
def cuts(a,b,lo,hi,avoid=(),off=0.):
    """joints between a and b with random stone lengths, never close to the points in avoid"""
    x=[a]; 
    while True:
        l=g.uniform(lo,hi); 
        if len(x)==1: l*=(.55+off)
        n=x[-1]+l
        if b-n<lo*.62: break
        for c in avoid:
            if abs(n-c)<.24: n=c+(.26 if n>=c else -.26)
        if n<=x[-1]+.2: n=x[-1]+l
        if b-n<lo*.5: break
        x.append(n)
    x.append(b); return np.array(x)
# course levels, shared by all faces so the bed joints run through
lev=[ZTOP]
while lev[-1]>RZ-92: lev.append(lev[-1]-g.uniform(.37,.52))
lev=np.array(lev)
def ground(s,n): p=at(np.array([s]),np.array([n]),0.); return float(height(p[:,0],p[:,1])[0])
def face(n0,sg):
    def f(u,v): return at(u,n0*sg,v),nin(u)*sg
    return f
def spandrels():
    cs=(np.arange(SPANS)+.5)*PITCH; re=RI+RING
    for sg in (1,-1):
        fun=face(WT,sg)
        for i in range(len(lev)-1):
            z1,z0=lev[i],lev[i+1]
            if z1<ZS+.05: break
            z0=max(z0,ZS); h1=np.sqrt(max(re*re-(z1-ZS)**2,0)) if z1-ZS<re else 0.; h0=np.sqrt(max(re*re-(z0-ZS)**2,0)) if z0-ZS<re else 0.
            # wall pieces between neighbouring arch rings (ends run into the abutments)
            ed=[-3.2]+[c for c in cs]+[L_ARC+3.2]
            if h0==0 and h1==0: iv=[((ed[0],ed[0]),(ed[-1],ed[-1]))]
            else:
                iv=[]
                for k in range(SPANS+1):
                    l=(ed[0],ed[0]) if k==0 else (cs[k-1]+h0,cs[k-1]+h1); r=(ed[-1],ed[-1]) if k==SPANS else (cs[k]-h0,cs[k]-h1); iv.append((l,r))
            if h0>0 and h1==0:
                # course that just clears the crowns: straight ends, and small stones riding on the ring
                iv=[((l[0],l[0]),(r[0],r[0])) for l,r in iv]
                for c in cs:
                    x=np.linspace(c-h0,c+h0,max(int(round(2*h0/.62)),3)+1)
                    for u,w in zip(x[:-1],x[1:]): zz=ZS+np.sqrt(re*re-min(max(abs(u-c),abs(w-c)),re)**2)-.03; emit(fun,((u,zz),(w,zz),(w,z1),(u,z1)),8,6,tone=g.normal())
            for (l0,l1),(r0,r1) in iv:
                a,b=max(l0,l1),min(r0,r1)
                if b-a<.35:
                    if min(r0,r1)-max(l0,l1)>.12: emit(fun,((l0,z0),(r0,z0),(r1,z1),(l1,z1)),6,6,tone=g.normal())
                    continue
                x=cuts(a,b,.55,1.15,off=.5*(i%2))
                for j in range(len(x)-1):
                    q=[x[j],x[j+1],x[j+1],x[j]]
                    if j==0: q[0],q[3]=l0,l1
                    if j==len(x)-2: q[1],q[2]=r0,r1
                    if abs(q[1]-q[0])<.13 or abs(q[2]-q[3])<.13: q=[q[0],max(q[1],q[0]+.13),max(q[2],q[3]+.13),q[3]]
                    emit(fun,((q[0],z0),(q[1],z0),(q[2],z1),(q[3],z1)),8,7,tone=g.normal(),zone=1)
def barrels():
    for k in range(SPANS):
        c=(k+.5)*PITCH; m=76; ang=np.linspace(0,np.pi,m+1); T=RING; tot=2*T+2*WT
        for i in range(m):
            a0,a1=ang[i],ang[i+1]; rg=RING; 
            def fun(w,a,rg=rg):
                w=np.asarray(w,float); a=np.asarray(a,float); rr=RI+np.where(w<T,T-w,np.where(w>T+2*WT,w-T-2*WT,0.)); n=np.where(w<T,WT,np.where(w>T+2*WT,-WT,WT-(w-T))); s=c+rr*np.cos(a); z=ZS+rr*np.sin(a); p=at(s,n,z)
                rad=tan(s)*(-np.cos(a))[...,None]+np.stack([np.zeros_like(a),np.zeros_like(a),-np.sin(a)],-1); fr=nin(s); N=np.where((w<T-1e-6)[...,None],fr,np.where((w>T+2*WT+1e-6)[...,None],-fr,rad))
                ed=np.abs(w-T)<1e-4; N=np.where(ed[...,None],fr+rad,N); ed=np.abs(w-T-2*WT)<1e-4; N=np.where(ed[...,None],-fr+rad,N); return p,N
            q0=g.uniform(.45,.62) if i%2 else g.uniform(.80,1.0); q1=g.uniform(.45,.62) if i%2 else g.uniform(.80,1.0); st=T-rg
            emit(fun,((st,a0),(T+q0,a0),(T+q0,a1),(st,a1)),10,6,corner=T,boss=.018,tone=g.normal()+.35,zone=2)
            x=cuts(T+q0,T+2*WT-q1,.6,1.05,off=.5*(i%2))
            for j in range(len(x)-1): emit(fun,((x[j],a0),(x[j+1],a0),(x[j+1],a1),(x[j],a1)),7,6,boss=.012,tone=g.normal(),zone=3)
            emit(fun,((T+2*WT-q1,a0),(2*T+2*WT-st,a0),(2*T+2*WT-st,a1),(T+2*WT-q1,a1)),10,6,corner=T+2*WT,boss=.018,tone=g.normal()+.35,zone=2)
def approach():
    """dry stone retaining wall that carries the line from the abutment towards the camera"""
    fun=face(WT,1)
    for i in range(len(lev)-1):
        z1,z0=lev[i],lev[i+1]
        if z1<RZ-11.5: break
        x=cuts(L_ARC+3.2,WALL_END,.55,1.25,off=.5*(i%2))
        for j in range(len(x)-1): emit(fun,((x[j],z0),(x[j+1],z0),(x[j+1],z1),(x[j],z1)),8,7,tone=g.normal(),zone=1)
PIER=[]
def piers():
    for k in range(0,SPANS+1):
        c=k*PITCH; 
        if k==0 or k==SPANS: continue
        zg=min(ground(c+a,b) for a in(-2.5,2.5) for b in(-3,3))-1.2; PIER.append((k,c,zg))
        def dims(z): d=np.maximum(ZS-np.asarray(z,float),0); base=np.clip((zg+3.4-np.asarray(z))/.01,0,1)*.28; return (PITCH-2*RI)/2+d/44.+base, WT+d/36.+base   # half sizes along and across
        def fun(u,z):
            u=np.asarray(u,float); hs,hn=dims(z); 
            # u: 0..4, one unit per side, corners at whole numbers
            u=u%4.; k4=np.floor(u+1e-9).astype(int)%4; t=(u-np.floor(u+1e-9))*2-1
            s=np.select([k4==0,k4==1,k4==2,k4==3],[t*hs,hs,-t*hs,-hs]); n=np.select([k4==0,k4==1,k4==2,k4==3],[hn,-t*hn,-hn,t*hn]); p=at(c+s,n,z); fi,ta=nin(c+s),tan(c+s)
            N=np.select([(k4==0)[...,None],(k4==1)[...,None],(k4==2)[...,None],(k4==3)[...,None]],[fi,ta,-fi,-ta]); cor=np.abs(u-np.round(u))<1e-6
            if np.any(cor):
                r=np.round(u).astype(int)%4; Nc=np.select([(r==0)[...,None],(r==1)[...,None],(r==2)[...,None],(r==3)[...,None]],[fi-ta,fi+ta,-fi+ta,-fi-ta]); N=np.where(cor[...,None],Nc,N)
            return p,N
        for i in range(len(lev)-1):
            z1,z0=lev[i],lev[i+1]
            if z1>ZS-.05: z1=ZS if z0<ZS else None
            if z1 is None: continue
            if z1<zg: break
            hs,hn=dims((z0+z1)/2); wid=[2*float(hs),2*float(hn)]*2
            # joints in metres round the pier, alternating long and short sides at the quoins
            js=[]; 
            for sd in range(4):
                w=wid[sd]; qa=(.78 if (i+sd)%2 else .40)+g.uniform(-.05,.05); qb=(.40 if (i+sd)%2 else .78)+g.uniform(-.05,.05); x=cuts(qa,w-qb,.55,1.1,off=.5*(i%2)); js+= [sd+v/w for v in x]
            js=np.array(js); m=len(js)
            for j in range(m):
                a=js[j]; b=js[(j+1)%m]+(4 if j==m-1 else 0)
                if b-a<.02: continue
                co=[q for q in range(1,5) if a+1e-4<q<b-1e-4]; emit(fun,((a,z0),(b,z0),(b,z1),(a,z1)),10 if co else 8,7,corner=co[0] if co else None,boss=.05,tone=g.normal(),zone=4)
def fix_metric():
    pass
_e=emit
def emit_scaled(fun,uv4,nu,nv_,corner=None,**k):
    """pier and barrel parameters are not metres: measure the real size for joints and rims"""
    (a0,b0),(a1,_),(_,_),(_,b1)=uv4; X,_n=fun(np.array([a0,a1,a0]),np.array([b0,b0,b1])); wu=np.linalg.norm(X[1]-X[0]); 
    if corner is not None: Y,_n=fun(np.array([a0,corner,a1]),np.array([b0,b0,b0])); wu=np.linalg.norm(Y[1]-Y[0])+np.linalg.norm(Y[2]-Y[1])
    wv=np.linalg.norm(X[2]-X[0]); su,sv=wu/max(abs(a1-a0),1e-6),wv/max(abs(b1-b0),1e-6)
    def f2(u,v): return fun(np.asarray(u)/su,np.asarray(v)/sv)
    q=tuple((a*su,b*sv) for a,b in uv4); 
    def f3(u,v):
        u=np.asarray(u)/su; v=np.asarray(v)/sv
        if corner is not None: u=np.where(np.abs(u-corner)<1e-7,corner,u)
        return fun(u,v)
    _e(f3,q,nu,nv_,corner=None if corner is None else corner*su,**k)
def finish(path,**extra):
    v=np.concatenate(V); f=np.concatenate(F); sid=np.concatenate(SID)
    # rough hewn surface: noise pushed along the face normals (estimated from the mesh)
    e1=v[f[:,1]]-v[f[:,0]]; e2=v[f[:,3]]-v[f[:,0]]; fn=np.cross(e1,e2); N=np.zeros_like(v); [np.add.at(N,f[:,i],fn) for i in range(4)]; N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9
    o=(sid%977)*3.7; n1=fbm(v[:,0]+o,v[:,1]-o,v[:,2]+o*.3,scale=.42,oct=4,seed=90); n2=ridged(v[:,0]+o,v[:,1]+o,v[:,2]-o,scale=.34,oct=4,seed=91)-.4; pl=np.concatenate([np.r_[l[1].ravel(),np.zeros(len(vv)-l[1].size)] for l,vv in zip(LOC,V)]); v=v+N*((n1*.050+n2*.042)*(.25+.75*pl))[:,None]
    np.savez(path,v=v.astype(np.float32),f=f.astype(np.int32),sid=sid.astype(np.int32),tone=np.concatenate(TONE).astype(np.float32),cv=np.concatenate(CORE_V).astype(np.float32),cf=np.concatenate(CORE_F).astype(np.int32),**extra); return len(v),len(f)
if __name__=='__main__':
    t=time.time(); spandrels(); approach(); a=nv[2]; emit=emit_scaled; barrels(); b=nv[2]; piers(); print('stones',a,b-a,nv[2]-b,'total',nv[2],round(time.time()-t,1),'s')
    print(finish(G+'via.npz',pier=np.array(PIER)),round(time.time()-t,1),'s'); print('piers',[(p[0],round(float(p[1]),1),round(float(ZS-p[2]),1)) for p in PIER])
