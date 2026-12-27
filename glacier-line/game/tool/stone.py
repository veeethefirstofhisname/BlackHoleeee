"""masonry, stone by stone, as pieces that fit together: wall pieces, copings, low walls beside the road, arches, piers. The same way of laying stones as in the great viaduct, but finer
stone.py [names]   writes game/pkg/mod/*.glm"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); from model import *; import json,os
sys.path.insert(0,W0+'b3d/py'); from noise import fbm,ridged
OUT=W0+'b3d/game/pkg/mod/'
class Stones:
    """x along the wall, z up, the visible side looks to -y (towards the valley)"""
    def __init__(s,seed,cell=.045): s.g=np.random.default_rng(seed); s.cell=cell; s.V,s.F,s.S,s.T,s.P,s.K=[],[],[],[],[],[]; s.n=0; s.CV,s.CF,s.cn=[],[],0; s.id=seed*61
    def cuts(s,a,b,lo,hi,off=0.):
        x=[a]
        while True:
            l=s.g.uniform(lo,hi)*(.55+off if len(x)==1 else 1); n=x[-1]+l
            if b-n<lo*.62: break
            x.append(n)
        x.append(b); return np.array(x)
    def emit(s,fun,q,corner=None,boss=.045,gap=.010,tone=None,kind=0,back=.10,size=None,bed=True):
        """one stone: q = its four corners in the plane (u0v0,u1v0,u1v1,u0v1); fun(u,v) -> places, directions; corner = u of an edge of the building inside the stone; size = real width and height if u,v are no metres"""
        (a0,b0),(a1,b1),(a2,b2),(a3,b3)=q; g=s.g; wu,wv=size or (max(abs(a1-a0),abs(a2-a3)),max(abs(b3-b0),abs(b2-b1))); nu,nv=int(np.clip(wu/s.cell+4,7,40)),int(np.clip(wv/s.cell+4,7,30))
        rim=lambda n,w:(lambda e1,e2:np.r_[0,e1,np.linspace(e2,1-e2,n-4),1-e1,1])(min(.016/w,.10),min(.045/w,.24)); p,r=rim(nu,wu),rim(nv,wv)
        if corner is not None: c=(corner-min(a0,a3))/max(max(a1,a2)-min(a0,a3),1e-6); j=int(np.clip(np.argmin(np.abs(p-c)),1,nu-2)); p=np.where(np.arange(nu)<=j,p/p[j]*c,c+(p-p[j])/(1-p[j])*(1-c))
        P,Q=np.meshgrid(p,r); pp,qq=np.clip(P,gap/wu,1-gap/wu),np.clip(Q,gap/wv,1-gap/wv); U=(a0*(1-pp)+a1*pp)*(1-qq)+(a3*(1-pp)+a2*pp)*qq; W=(b0*(1-pp)+b1*pp)*(1-qq)+(b3*(1-pp)+b2*pp)*qq
        # a slightly crooked outline
        X,N=fun(U,W); e=np.minimum(np.minimum(P,1-P)*wu,np.minimum(Q,1-Q)*wv); pil=np.clip(e/.026,0,1); pil=pil*(2-pil); tl=g.normal(0,.010,2); d=-.030+pil*(.030+g.uniform(0,.020)+(tl[0]*(P-.5)+tl[1]*(Q-.5))*2+boss*g.uniform(.25,1.1)*np.clip(e/.09,0,1)**.55)
        o=g.uniform(0,900,3); x=X+o; x=x.reshape(-1,3); rg=(fbm(x[:,0],x[:,1],x[:,2],scale=.40,oct=6,seed=90)*.050+(ridged(x[:,0],x[:,1],x[:,2],scale=.30,oct=6,seed=91)-.4)*.042+fbm(x[:,0],x[:,1],x[:,2],scale=.05,oct=3,seed=92)*.006).reshape(P.shape)*(boss/.045)**.5; d=d+rg*(.22+.78*pil); X=X+N*d[...,None]
        n=nu*nv; i=np.arange((nv-1)*(nu-1)); rr,c=divmod(i,nu-1); f0=rr*nu+c; F=[np.stack([f0,f0+1,f0+nu+1],1),np.stack([f0,f0+nu+1,f0+nu],1)]; ring=np.r_[np.arange(nu),np.arange(1,nv)*nu+nu-1,(nv-1)*nu+np.arange(nu-2,-1,-1),np.arange(nv-2,0,-1)*nu]; bk=(X-N*(back+d[...,None])).reshape(-1,3)[ring]; m=len(ring); k=np.arange(m); F+=[np.stack([ring[k],n+k,n+(k+1)%m],1),np.stack([ring[k],n+(k+1)%m,ring[(k+1)%m]],1)]
        v=np.concatenate([X.reshape(-1,3),bk]); s.V.append(v); s.F.append(np.concatenate(F)+s.n); s.n+=len(v); s.S.append(np.full(len(v),s.id)); s.T.append(np.full(len(v),g.normal() if tone is None else tone)); s.K.append(np.full(len(s.F[-1]),kind)); s.id+=1
        if bed:                                                                    # mortar bed behind it
            cu=[a0,a1,a2,a3]; cw=[b0,b1,b2,b3]; U,W=(np.array([[a0,corner,a1],[a3,corner,a2]]),np.array([[b0,b0,b1],[b3,b3,b2]])) if corner is not None else (np.array([[a0,a1],[a3,a2]]),np.array([[b0,b1],[b3,b2]])); X,N=fun(U,W); X=(X-N*.024).reshape(-1,3); w=U.shape[1]; s.CV.append(X); s.CF+=[[[j+s.cn,j+1+s.cn,j+1+w+s.cn],[j+s.cn,j+1+w+s.cn,j+w+s.cn]] for j in range(w-1)]; s.cn+=len(X)
    def rect(s,fun,u0,u1,v0,v1,**k): s.emit(fun,((u0,v0),(u1,v0),(u1,v1),(u0,v1)),**k)
    def save(s,name,err=.0022,at=(0,0,0),folder=OUT,mats=('ashlar_game','coping_game')):
        """thins the mesh where nothing is lost and writes it: stones, copings, mortar"""
        v=np.concatenate(s.V).astype(np.float64); f=np.concatenate(s.F).astype(np.int64); k=np.concatenate(s.K); sid=np.concatenate(s.S).astype(np.float32); tn=np.concatenate(s.T).astype(np.float32); A,B,C=(v[f[:,i]] for i in(0,1,2)); fn=np.cross(B-A,C-A); no=np.zeros_like(v); [np.add.at(no,f[:,i],fn) for i in(0,1,2)]; no/=np.linalg.norm(no,axis=1,keepdims=True)+1e-12; L=np.zeros((len(v),8),np.float32); L[:,3]=sid; L[:,4]=tn; L[:,2]=(sid*.61803)%1.
        vv,nn,ll,ff,parts,nv,nt=[],[],[],[],[],0,0
        for j,m in enumerate(mats):
            q=f[k==j]
            if not len(q): continue
            out=np.empty(q.size,np.uint32); rr=np.zeros(1,np.float32); c=mo.simplify_with_attributes(out,q.astype(np.uint32).reshape(-1).copy(),v.astype(np.float32),no.astype(np.float32).copy(),np.full(3,.004,np.float32),target_index_count=0,target_error=err,options=mo.SIMPLIFY_ERROR_ABSOLUTE,result_error=rr); q=out[:c].reshape(-1,3); u=np.unique(q); r=np.zeros(len(v),np.int64); r[u]=np.arange(len(u)); vv.append(v[u]); nn.append(no[u]); ll.append(L[u]); ff.append(r[q]+nv); parts.append([m,nt,len(q)]); nv+=len(u); nt+=len(q)
        if s.CV: cv=np.concatenate(s.CV); cf=np.array(s.CF).reshape(-1,3); A,B,C=(cv[cf[:,i]] for i in(0,1,2)); fn=np.cross(B-A,C-A); no=np.zeros_like(cv); [np.add.at(no,cf[:,i],fn) for i in(0,1,2)]; no/=np.linalg.norm(no,axis=1,keepdims=True)+1e-12; vv.append(cv); nn.append(no); ll.append(np.zeros((len(cv),8),np.float32)); ff.append(cf+nv); parts.append(['mortar_game',nt,len(cf)]); nt+=len(cf)
        os.makedirs(folder,exist_ok=True); v,n,L,f=np.concatenate(vv),np.concatenate(nn),np.concatenate(ll),np.concatenate(ff); by=glm.write(folder+name+'.glm',v-np.array(at),n,L,f,parts,step=.0005,cstep=[1/4096.]*2+[1/255.,1.,1/64.,1/255.,1/255.,1/255.],name=name,lib='game',kind='solid',at=[float(a) for a in at]); print('%-12s stones %4d triangles %6d of %6d  %4d kB'%(name,len(s.V),nt,len(np.concatenate(s.F)),by/1000),'size',(v.max(0)-v.min(0)).round(2)); return v,n,L,f,parts
def plane(y=0.,sg=-1):
    def f(u,v): u,v=np.broadcast_arrays(np.asarray(u,float),np.asarray(v,float)); return np.stack([u,np.full(u.shape,y),v],-1),np.broadcast_to(np.array([0.,sg,0.]),u.shape+(3,))
    return f
BED=[(0.,.31,.66,1.),(0.,.36,.64,1.),(0.,.33,.68,1.)]; TOOTH=(.0,.31,-.24)          # joints between the courses; every piece ends in the same teeth, so any two fit
def wall(name,seed,L=2.):
    """2 m long, 1 m high; rows and neighbours fit without a visible border"""
    s=Stones(seed); f=plane(); z=(0.,.335,.665,1.)
    for i in range(3):
        a,b=TOOTH[i],L+TOOTH[i]; x=s.cuts(a,b,.42,.95,off=.45*((i+seed)%2))
        for j in range(len(x)-1):
            if (x[j+1]-x[j])<.62 and s.g.random()<.22: m=z[i]+(z[i+1]-z[i])*s.g.uniform(.40,.60); s.rect(f,x[j],x[j+1],z[i],m,gap=.007); s.rect(f,x[j],x[j+1],m,z[i+1],gap=.007)        # two flat stones instead of one
            else: w=s.g.normal(0,.016,4); q=[[x[j],z[i]],[x[j+1],z[i]],[x[j+1],z[i+1]],[x[j],z[i+1]]]; s.emit(f,tuple(map(tuple,q)))
    return s.save(name)
def box(s,x0,x1,y0,y1,z0,z1,r=.02,kind=1,boss=.012,sides='bfud lr',seed=0,cell=.05,chip=.0,tone=None):
    """one dressed stone with rounded edges, closed all around. kind 1 = coping"""
    nx,ny,nz=(max(int((b-a)/cell),2) for a,b in((x0,x1),(y0,y1),(z0,z1))); g=s.g; lin=lambda a,b,n:np.r_[a,a+r*.35,np.linspace(a+r,b-r,n),b-r*.35,b]; X,Y,Z=lin(x0,x1,nx),lin(y0,y1,ny),lin(z0,z1,nz); V,F=[],[]; m=0
    c=np.array([(x0+x1)/2,(y0+y1)/2,(z0+z1)/2]); h=np.array([(x1-x0)/2,(y1-y0)/2,(z1-z0)/2])
    for ax,sg in((0,-1),(0,1),(1,-1),(1,1),(2,-1),(2,1)):
        A,B=[(Y,Z),(X,Z),(X,Y)][ax]; u,w=np.meshgrid(A,B,indexing='ij'); p=np.empty(u.shape+(3,)); k=[i for i in(0,1,2) if i!=ax]; p[...,ax]=(X,Y,Z)[ax][-1 if sg>0 else 0]; p[...,k[0]]=u; p[...,k[1]]=w; a,b=u.shape; i=np.arange(a*b).reshape(a,b); q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4); flip=(sg>0)!=(ax==1); q=q if flip else q[:,::-1]; V.append(p.reshape(-1,3)); F.append(np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]])+m); m+=a*b
    v=np.concatenate(V); f=np.concatenate(F); key=np.round((v-v.min(0))/1e-5).astype(np.int64); key=(key[:,0]<<42)|(key[:,1]<<21)|key[:,2]; _,ix,inv=np.unique(key,return_index=True,return_inverse=True); v=v[ix]; f=inv.reshape(-1)[f]
    d=v-c; inner=np.clip(d,-(h-r),h-r); e=d-inner; l=np.linalg.norm(e,axis=1,keepdims=True); n=e/np.maximum(l,1e-9); v=c+inner+n*np.minimum(l,r); o=g.uniform(0,900,3); x=v+o; v=v+n*((fbm(x[:,0],x[:,1],x[:,2],scale=.35,oct=5,seed=95)*boss+fbm(x[:,0],x[:,1],x[:,2],scale=.06,oct=3,seed=96)*boss*.35)[:,None]); v=v+(np.array(g.normal(0,.0022,3)))
    s.V.append(v); s.F.append(f+s.n); s.n+=len(v); s.S.append(np.full(len(v),s.id)); s.T.append(np.full(len(v),g.normal() if tone is None else tone)); s.K.append(np.full(len(f),kind)); s.id+=1
def coping(name,seed,L=2.,d=(-.10,.34),z=(0.,.13)):
    """flat slabs on top of a wall; y from -d (outside) to +d (road side)"""
    s=Stones(seed); x=s.cuts(0.,L,.55,1.05,off=.45*(seed%2)); [box(s,a+.005,b-.005,d[0]+s.g.normal(0,.008),d[1]+s.g.normal(0,.01),z[0],z[1]+s.g.normal(0,.006),r=.018) for a,b in zip(x[:-1],x[1:])]; return s.save(name)
def parapet(name,seed,L=3.,T=.40,H=.52):
    """low wall beside the drop: both faces, two ends, slabs on top. It stands on y -T..0 (0 = side of the road), x from 0 to L"""
    s=Stones(seed); P=2*(L+T)
    def fun(u,v):
        u,v=np.broadcast_arrays(np.asarray(u,float)%P,np.asarray(v,float)); cor=np.zeros(u.shape,bool); s1,s2,s3=L,L+T,2*L+T; a=u<s1; b=(u>=s1)&(u<s2); c=(u>=s2)&(u<s3); x=np.where(a,u,np.where(b,L,np.where(c,L-(u-s2),0.))); y=np.where(a,-T,np.where(b,-T+(u-s1),np.where(c,0.,-(u-s3)))); nx=np.where(b,1.,np.where(a|c,0.,-1.)); ny=np.where(a,-1.,np.where(c,1.,0.)); n=np.stack([nx,ny,np.zeros(u.shape)],-1)
        for q,m in((0.,(-1,-1)),(s1,(1,-1)),(s2,(1,1)),(s3,(-1,1))): n=np.where((np.abs(u-q)<1e-6)[...,None],np.array([m[0],m[1],0.]),n)
        return np.stack([x,y,v],-1),n
    z=(-.25,.02,.28,H); C=[0.,L,L+T,2*L+T]
    for i in range(3):
        js=[]; qa=.30 if i%2 else .20
        for a,b in((0.,L),(L+T,2*L+T)): js+=list(s.cuts(a+(.52 if i%2 else .26),b-(.26 if i%2 else .52),.42,.85,off=.4*(i%2)))
        js=np.sort(np.array(js)); m=len(js)
        for j in range(m):
            a=js[j]; b=js[(j+1)%m]+(P if j==m-1 else 0); co=[q for q in C+[P] if a+1e-4<q<b-1e-4]
            if len(co)==2: mid=(co[0]+co[1])/2; s.emit(fun,((a,z[i]),(mid,z[i]),(mid,z[i+1]),(a,z[i+1])),corner=co[0]); s.emit(fun,((mid,z[i]),(b,z[i]),(b,z[i+1]),(mid,z[i+1])),corner=co[1]); continue
            s.emit(fun,((a,z[i]),(b,z[i]),(b,z[i+1]),(a,z[i+1])),corner=co[0] if co else None)
    x=s.cuts(-.05,L+.05,.75,1.25,off=.45*(seed%2)); [box(s,a+.005,b-.005,-T-.05+s.g.normal(0,.007),.05+s.g.normal(0,.007),H,H+.15+s.g.normal(0,.006),r=.022) for a,b in zip(x[:-1],x[1:])]; return s.save(name)
def guard(name,seed):
    """a single granite post beside a track"""
    s=Stones(seed); w=.13; box(s,-w,w,-w,w,-.45,.72+s.g.normal(0,.05),r=.045,boss=.045,cell=.025); return s.save(name,err=.0015)
def arch(name,seed,L,R,T,ring,fill,rough=.040):
    """one span of a bridge, x 0..L, the top of the masonry at z 0: ring of wedge stones, inside of the vault, both faces up to the top. Ends in the same teeth, so spans and piers join"""
    s=Stones(seed,cell=.06); c=L/2; zs=-(R+ring+fill); re=R+ring; n=max(int(round(-zs/.42)),3); lev=np.linspace(0,zs,n+1); lev[1:-1]+=s.g.uniform(-.03,.03,n-1); lev[-1]=zs; teeth=lambda i:(.0,.30,-.26)[i%3]
    for sg in(-1,1):
        f0=plane(0.,sg); f=lambda u,v,f0=f0,sg=sg:(lambda p,q:(p+np.array([0.,sg*T,0.]),q))(*f0(u,v))
        for i in range(n):
            z1,z0=lev[i],lev[i+1]; w=lambda z:np.sqrt(max(re*re-(z-zs)**2,0.)); h1,h0=w(z1),w(z0); A,B=teeth(i),L+teeth(i)
            if h0==0 and h1==0: iv=[((A,A),(B,B))]
            elif h1==0:                                                             # the row that rides on the crown
                x=np.linspace(c-h0,c+h0,max(int(round(2*h0/.55)),3)+1)
                for u,v in zip(x[:-1],x[1:]): zz=zs+np.sqrt(max(re*re-min(max(abs(u-c),abs(v-c)),re)**2,0))-.02; s.emit(f,((u,min(zz,z1-.05)),(v,min(zz,z1-.05)),(v,z1),(u,z1)),boss=rough)
                iv=[((A,A),(c-h0,c-h0)),((c+h0,c+h0),(B,B))]
            else: iv=[((A,A),(c-h0,c-h1)),((c+h0,c+h1),(B,B))]
            for (l0,l1),(r0,r1) in iv:
                a,b=max(l0,l1),min(r0,r1)
                if b-a<.30:
                    if min(r0,r1)-max(l0,l1)>.06: s.emit(f,((l0,z0),(r0,z0),(r1,z1),(l1,z1)),boss=rough)
                    elif r0-l0>.15: s.emit(f,((l0,z0),(r0,z0),(max(r1,l1+.03),z1),(l1,z1)),boss=rough*.5)
                    continue
                x=s.cuts(a,b,.45,.95,off=.45*(i%2))
                for j in range(len(x)-1):
                    q=[x[j],x[j+1],x[j+1],x[j]]
                    if j==0: q[0],q[3]=l0,l1
                    if j==len(x)-2: q[1],q[2]=r0,r1
                    s.emit(f,((q[0],z0),(q[1],z0),(q[2],z1),(q[3],z1)),boss=rough)
    # vault: w runs around the edge: front of the ring, inside, back of the ring
    m=int(round(np.pi*R/.40))|1; an=np.linspace(0,np.pi,m+1); tot=2*ring+2*T
    def fv(w,a):
        w,a=np.broadcast_arrays(np.asarray(w,float),np.asarray(a,float)); rr=R+np.where(w<ring,ring-w,np.where(w>ring+2*T,w-ring-2*T,0.)); y=np.where(w<ring,-T,np.where(w>ring+2*T,T,-T+(w-ring))); p=np.stack([c+rr*np.cos(a),y,zs+rr*np.sin(a)],-1); rad=np.stack([-np.cos(a),np.zeros(a.shape),-np.sin(a)],-1); fr=np.array([0.,-1.,0.]); N=np.where((w<ring-1e-6)[...,None],fr,np.where((w>ring+2*T+1e-6)[...,None],-fr,rad)); e=np.abs(w-ring)<1e-5; N=np.where(e[...,None],fr+rad,N); e=np.abs(w-ring-2*T)<1e-5; return p,np.where(e[...,None],-fr+rad,N)
    for i in range(m):
        a0,a1=an[i],an[i+1]; h=(R+ring*.3)*(a1-a0); q0,q1=[(s.g.uniform(.36,.48) if (i+k)%2 else s.g.uniform(.66,.82)) for k in(0,1)]; tn=s.g.normal()*.7+.35
        s.emit(fv,((0,a0),(ring+q0,a0),(ring+q0,a1),(0,a1)),corner=ring,boss=.016,tone=tn,size=(ring+q0,h)); s.emit(fv,((ring+2*T-q1,a0),(tot,a0),(tot,a1),(ring+2*T-q1,a1)),corner=ring+2*T,boss=.016,tone=tn,size=(ring+q1,h)); x=s.cuts(ring+q0,ring+2*T-q1,.6,1.1,off=.45*(i%2))
        for j in range(len(x)-1): s.emit(fv,((x[j],a0),(x[j+1],a0),(x[j+1],a1),(x[j],a1)),boss=.012,size=(x[j+1]-x[j],h))
    return s.save(name,err=.004)
def pier(name,seed,hx,hy,H=1.,grow=(.022,.028),n=None,boss=.05):
    """a layer of a pier, H high, from z -H to 0; half sizes hx,hy at the top, a little more below. Four sides"""
    s=Stones(seed,cell=.055); n=n or max(int(round(H/.40)),1); lev=np.linspace(0,-H,n+1); dm=lambda z:(hx-np.asarray(z)*grow[0],hy-np.asarray(z)*grow[1])
    def fun(u,z):
        u,z=np.broadcast_arrays(np.asarray(u,float)%4.,np.asarray(z,float)); hs,hn=dm(z); k=np.floor(u+1e-9).astype(int)%4; t=(u-np.floor(u+1e-9))*2-1; x=np.select([k==0,k==1,k==2,k==3],[t*hs,hs,-t*hs,-hs]); y=np.select([k==0,k==1,k==2,k==3],[-hn,t*hn,hn,-t*hn]); D=np.array([[0,-1,0],[1,0,0],[0,1,0],[-1,0,0.]]); N=D[k]; e=np.abs(u-np.round(u))<1e-6; r=np.round(u).astype(int)%4; return np.stack([x,y,z],-1),np.where(e[...,None],D[r]+D[(r-1)%4],N)
    for i in range(n):
        z1,z0=lev[i],lev[i+1]; js=[]
        for sd in range(4): w=2*float(dm((z0+z1)/2)[sd%2]); qa=(.72 if (i+sd)%2 else .38)+s.g.uniform(-.05,.05); qb=(.38 if (i+sd)%2 else .72)+s.g.uniform(-.05,.05); js+=[sd+v/w for v in (s.cuts(qa,w-qb,.5,1.0,off=.45*(i%2)) if w-qa-qb>.3 else [min(qa,w*.5)])]
        m=len(js)
        for j in range(m):
            a=js[j]; b=js[(j+1)%m]+(4 if j==m-1 else 0); co=[q for q in range(1,5) if a+1e-4<q<b-1e-4]; ln=lambda p,q:2*float(dm((z0+z1)/2)[int(np.floor((p+q)/2+1e-9))%2])*(q-p); wd=ln(a,co[0])+ln(co[0],b) if co else ln(a,b); s.emit(fun,((a,z0),(b,z0),(b,z1),(a,z1)),corner=co[0] if co else None,boss=boss,size=(wd,z1-z0))
    return s.save(name,err=.004)
def impost(name,seed,hx,hy,h=.32,out=.11):
    """projecting layer on top of a pier; it also hides the joints where the bridge bends"""
    s=Stones(seed); x=s.cuts(-hy-out,hy+out,.8,1.3); [box(s,sg*(hx+out) if sg<0 else 0.,0. if sg<0 else hx+out,a+.005,b-.005,-h,0,r=.03,kind=0,boss=.03) for a,b in zip(x[:-1],x[1:]) for sg in(-1,1)]; return s.save(name)
ROAD=dict(L=10.,R=3.9,T=3.2,ring=.52,fill=.42); RAIL=dict(L=12.,R=4.55,T=2.12,ring=.78,fill=.36)
if __name__=='__main__':
    J=dict(**{'wall_%d'%i:(wall,20+i) for i in range(6)},**{'coping_%d'%i:(coping,40+i) for i in range(3)},**{'parapet_%d'%i:(parapet,60+i) for i in range(4)},**{'guard_%d'%i:(guard,80+i) for i in range(3)})
    J.update({'arch_road_%d'%i:(lambda k,a:arch(k,a,**ROAD),100+i) for i in range(2)}); J.update({'arch_rail_%d'%i:(lambda k,a:arch(k,a,**RAIL),110+i) for i in range(3)})
    J.update({'pier_road_%d'%i:(lambda k,a:pier(k,a,(ROAD['L']-2*ROAD['R'])/2,ROAD['T']),120+i) for i in range(2)}); J.update({'pier_rail_%d'%i:(lambda k,a:pier(k,a,(RAIL['L']-2*RAIL['R'])/2,RAIL['T'],H=2.),130+i) for i in range(4)})
    J['impost_road']=(lambda k,a:impost(k,a,(ROAD['L']-2*ROAD['R'])/2,ROAD['T']),140); J['impost_rail']=(lambda k,a:impost(k,a,(RAIL['L']-2*RAIL['R'])/2,RAIL['T']),141)
    for k,(f,a) in J.items():
        if len(sys.argv)<2 or any(k.startswith(b) for b in sys.argv[1:]): f(k,a)
