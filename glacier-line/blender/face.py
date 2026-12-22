"""spectacles made to measure, and beards grown strand by strand"""
from mats import *
from hair import curves,hair_mat
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
def middle(v,R=None):
    """centre between the eyes and half their distance; v: points of both eyeballs"""
    u=(v-v.mean(0))@(np.eye(3) if R is None else R); a,b=v[u[:,0]>0].mean(0),v[u[:,0]<0].mean(0); return (a+b)/2,np.linalg.norm(a-b)/2
def turned(rig,b='head'): p=rig.pose.bones[b]; return np.array((p.matrix@p.bone.matrix_local.inverted()).to_3x3())
def marks(rig,m):
    """lip line, foot of the nose and chin, measured from between the eyes on the standing figure"""
    B=rig.data.bones; z=lambda n,t=True:float((B[n].tail_local if t else B[n].head_local).z-m[2]); return dict(lip=(z('oris05')+z('oris01'))/2,nose=z('special01'),chin=z('jaw'))
def tube(P,r,n=8,flat=1.,closed=False):
    P=np.asarray(P,float); r=np.broadcast_to(r,len(P)); T=(np.roll(P,-1,0)-np.roll(P,1,0)) if closed else np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9; u=np.cross(T,[0,0,1.]); b=np.linalg.norm(u,axis=1)<.05; u[b]=np.cross(T[b],[1.,0,0]); u/=np.linalg.norm(u,axis=1,keepdims=True); 
    if closed: c=P.mean(0); u=P-c; u-=T*(u*T).sum(1,keepdims=True); u/=np.linalg.norm(u,axis=1,keepdims=True)
    w=np.cross(u,T); a=np.linspace(0,2*np.pi,n,endpoint=False); v=(P[:,None]+r[:,None,None]*(np.cos(a)[None,:,None]*u[:,None]+flat*np.sin(a)[None,:,None]*w[:,None])).reshape(-1,3); k=len(P); m=k if closed else k-1; i=(np.arange(m)*n)[:,None]; j=np.arange(n)[None]; f=np.stack([i+j,i+(j+1)%n,((i+n)%(k*n))+(j+1)%n,((i+n)%(k*n))+j],-1).reshape(-1,4); return v,f
STYLE=dict(round=(.0232,.0222,2.3,.00085,1.),square=(.0262,.0190,3.4,.0017,1.35),thin=(.0258,.0162,3.0,.0008,1.),large=(.0272,.0232,2.7,.0014,1.2))
def spectacles(name,R,m,e,skin,style,mats,coll,down=.0035):
    """rims in front of the eyes, bridge on the nose, temples laid along the head as far as the ears"""
    w,h,p,rr,fl=STYLE[style]; tr=BVHTree.FromPolygons(cov_(skin).tolist(),[tuple(q.vertices) for q in skin.data.polygons]); th=np.linspace(0,2*np.pi,60,endpoint=False); X=np.sign(np.cos(th))*np.abs(np.cos(th))**(2/p)*w; Z=np.sign(np.sin(th))*np.abs(np.sin(th))**(2/p)*h; W=lambda q:np.asarray(q)@R.T+m; y0=-.0262
    rim=lambda s,y:np.stack([s*(e+.0008)+X,y+.13*np.clip(np.abs(s*(e+.0008)+X)-e,0,1),Z-down],1)
    for _ in range(12):                                                              # far enough forward to touch neither brow nor cheek
        q=np.concatenate([rim(s,y0) for s in(-1,1)]); near=[tr.find_nearest(Vector(a),.02) for a in W(q)]; gap=[(Vector(a)-l).dot(n) for a,(l,n,_,d) in zip(W(q),near) if l is not None]
        if not gap or min(gap)>.0016: break
        y0-=.0009
    V=[];F=[];LV=[];LF=[];k=0;kl=0
    def add(v,f):
        nonlocal k; V.append(W(v)); F.append(f+k); k+=len(v)
    for s in(-1,1):
        P=rim(s,y0); add(*tube(P,rr,8,fl,True)); c=P.mean(0); n=len(P); r_=np.linspace(1,0,7); v=np.concatenate([c+(P-c)*t+[0,-.0022*(1-t*t),0] for t in r_]); i=(np.arange(6)*n)[:,None]; j=np.arange(n)[None]; LV.append(W(v)); LF.append(np.stack([i+j,i+(j+1)%n,i+(j+1)%n+n,i+j+n],-1).reshape(-1,4)+kl); kl+=len(v)
        hx=np.abs(P[:,0]).max(); zt=-down+h*.45; T=[(s*(hx-.0005),y0+.0045,zt),(s*(hx+.0022),y0+.0075,zt)]
        for y in np.linspace(.004,.074,12):
            z=zt+(.0125-zt)*np.clip(y/.07,0,1); hit=tr.ray_cast(Vector(W([s*.13,y,z])),Vector(R@np.array([-s,0,0.])),.13); x=hx+.003 if hit[0] is None else abs(((np.array(hit[0])-m)@R)[0])+.0022; x=min(max(x,.058),.092); T.append((s*x,y,z))
        T=np.array(T); x=np.abs(T[:,0]); x[2:]=np.maximum(x[2:],np.interp(T[2:,1],[T[1,1],T[-1,1]],[x[1],x[-1]])-.001); T[:,0]=s*np.convolve(np.r_[x[0],x,x[-1]],[.25,.5,.25],'valid'); T=np.concatenate([T,[(T[-1,0]*.985,.088,.004),(T[-1,0]*.96,.096,-.012),(T[-1,0]*.95,.099,-.024)]]); add(*tube(T,np.full(len(T),rr*1.05),8,1.9))
    b=np.linspace(-1,1,13); add(*tube(np.stack([b*(e+.0008-w*.985),y0-.0012*(1-b*b),-down+h*.18+.0030*(1-b*b)],1),rr,8))
    o=mesh('specs_'+name,np.concatenate(V),np.concatenate(F),mat=mats[0],coll=coll); o2=mesh('specglass_'+name,np.concatenate(LV),np.concatenate(LF),mat=mats[1],coll=coll); print('  spectacles',name,style,'lens',round(-y0*1000,1),'mm before the eyes'); return o,o2
def cov_(o): v=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',v); return v.reshape(-1,3)
def beard(name,R,m,L,skin,n,mk,mat,coll,seed=0,lip=True,only=False):
    """L: length in metres; mk: marks of the face; lip: with moustache; only: nothing but the moustache"""
    g=np.random.default_rng(seed); me=skin.data; me.calc_loop_triangles(); T=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('vertices',T); T=T.reshape(-1,3); V=cov_(skin); U=(V-m)@R; c=U[T].mean(1); T=T[(c[:,1]<.085)&(c[:,2]<.02)&(c[:,2]>mk['chin']-.05)&(np.abs(c[:,0])<.09)]; a=np.cross(U[T[:,1]]-U[T[:,0]],U[T[:,2]]-U[T[:,0]]); A=np.linalg.norm(a,axis=1); N=a/A[:,None]
    mz,cz,nz=mk['lip'],mk['chin'],mk['nose']; ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); k=g.choice(len(T),n*9,p=A/A.sum()); r1,r2=np.sqrt(g.random(n*9)),g.random(n*9); q=(1-r1)[:,None]*U[T[k,0]]+(r1*(1-r2))[:,None]*U[T[k,1]]+(r1*r2)[:,None]*U[T[k,2]]; nn=N[k]; x,y,z=q.T; ax=np.abs(x)
    t=np.clip((y+.004)/.066,0,1)**1.35; top=(mz+.007)*(1-t)+(-.010)*t; jaw=cz+(mz-.014-cz)*np.clip((y+.010)/.078,0,1); low=jaw-.013
    f=ss(-.004,.005,top-z)*ss(-.003,.006,z-low)*ss(.074,.066,y); out=((x/.0265)**2+((z-mz+.0015)/.0118)**2); f*=ss(.95,1.35,out)*(nn[:,1]<.55); f*=1-.75*np.exp(-((ax-.017)/.006)**2-((z-(mz-.016))/.006)**2)       # thinner beside the chin tuft
    mu=ss(.034,.028,ax)*ss(mz+.0035,mz+.0065,z)*ss(nz+.0030,nz-.0010,z)*(y<0)*(1-.55*np.exp(-(x/.0022)**2)); w=mu if only else np.maximum(f,mu*1.) if lip else f*(1-(mu>.05)); w=w*np.clip(.80+.5*np.sin(x*310+1)*np.sin(z*270)*np.sin(y*190),.35,1); keep=np.nonzero(g.random(n*9)<w)[0][:n]; q,nn,mu=q[keep],nn[keep],mu[keep]; x,y,z=q.T
    d=np.tile([0.,-.10,-1.],(len(q),1)); d[:,0]+=np.sign(x)*.55*(mu>.3); d[:,1]-=.25*(z<mz-.01); d-=nn*(d*nn).sum(1,keepdims=True); d/=np.linalg.norm(d,axis=1,keepdims=True)+1e-9; d+=g.normal(0,.22,d.shape); l=L*g.uniform(.55,1.1,len(q))*(1-.45*(mu>.3))*np.interp(y,[-.01,.06],[1.,.55]); s=np.linspace(0,1,7)[None,:,None]; lift=(.30 if L>.005 else .75)*g.uniform(.7,1.4,len(q)); X=q[:,None]+nn[:,None]*(.0001+l[:,None,None]*s*(1-.35*s)*lift[:,None,None])+d[:,None]*l[:,None,None]*s*(1-.12*s)+np.cumsum(g.normal(0,.05,(len(q),7,3))*l[:,None,None],1)*s
    X=X@R.T+m; o=curves('beard_'+name,X.astype(np.float32),np.full(len(X),7),mat,.000055 if L>.005 else .000045,.000028,coll); print('  beard',name,len(X),'strands',round(L*1000,1),'mm'); return o
def armhair(name,skin,rig,coll,mat,sh,n=5000,L=.010,seed=4):
    """fine hair on bare forearms, lying down towards the wrist"""
    g=np.random.default_rng(seed); me=skin.data; me.calc_loop_triangles(); T=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('vertices',T); T=T.reshape(-1,3); V=cov_(skin); c=V[T].mean(1); cr=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); A=np.linalg.norm(cr,axis=1); N=cr/(A[:,None]+1e-12); XX=[]
    for s in 'LR':
        E=np.array(rig.pose.bones['lowerarm01.'+s].head)+sh; W=np.array(rig.pose.bones['wrist.'+s].head)+sh; a=W-E; ln=np.linalg.norm(a); a/=ln; q=c-E; t=q@a; d=np.linalg.norm(q-t[:,None]*a,axis=1); k=np.nonzero((t>-.05)&(t<ln-.005)&(d<.075))[0]
        if len(k)<40: continue
        i=g.choice(k,n,p=A[k]/A[k].sum()); r1,r2=np.sqrt(g.random(n)),g.random(n); p=(1-r1)[:,None]*V[T[i,0]]+(r1*(1-r2))[:,None]*V[T[i,1]]+(r1*r2)[:,None]*V[T[i,2]]; nn=N[i]; tt=((p-E)@a)/ln; keep=g.random(n)<np.clip(.35+.65*np.clip(nn[:,2]*.8+.45,0,1),0,1)*np.clip((1.02-tt)/.12,0,1)*np.clip((tt+.25)/.3,0,1); p,nn=p[keep],nn[keep]; m=len(p); side=np.cross(nn,a); dr=a+side*g.normal(.35,.30,m)[:,None]; dr-=nn*(dr*nn).sum(1,keepdims=True); dr/=np.linalg.norm(dr,axis=1,keepdims=True)+1e-9; l=L*g.uniform(.5,1.35,m); u=np.linspace(0,1,6)[None,:,None]; X=p[:,None]+nn[:,None]*(.0001+l[:,None,None]*u*(.42-.30*u)*g.uniform(.6,1.4,m)[:,None,None])+dr[:,None]*l[:,None,None]*u*(1-.1*u)+side[:,None]*(l*g.normal(0,.22,m))[:,None,None]*u**2; XX.append(X)
    if XX: X=np.concatenate(XX).astype(np.float32); curves('armhair_'+name,X,np.full(len(X),6),mat,.000030,.000012,coll); print('  arm hair',name,len(X))
def hatband(name,hat,coll,height=.027):
    """ribbon with a flat bow round the crown of a hat, laid exactly on its shape"""
    v=np.empty(len(hat.data.vertices)*3); hat.data.vertices.foreach_get('co',v); v=v.reshape(-1,3); T=BVHTree.FromPolygons([tuple(p) for p in v],[tuple(p.vertices) for p in hat.data.polygons]); c=v[v[:,2]>v[:,2].max()-.05].mean(0); n=180; th=np.linspace(0,2*np.pi,n,endpoint=False); zs=np.arange(v[:,2].max()-.03,v[:,2].min()-.004,-.0015); R=np.full((n,len(zs)),np.nan)
    for i,a in enumerate(th):
        last=None
        for k,z in enumerate(zs):
            h=T.ray_cast(Vector((c[0],c[1],z)),Vector((math.cos(a),math.sin(a),0)))
            if h[0] is None or (last and h[3]-last>.006): break
            R[i,k]=last=h[3]
    low=np.array([zs[np.nonzero(~np.isnan(r))[0][-1]] if (~np.isnan(r)).any() else np.nan for r in R]); low=np.where(np.isnan(low),np.nanmedian(low),low); ker=np.exp(-.5*(np.arange(-14,15)/6.)**2); ker/=ker.sum(); wrap=lambda q:np.convolve(np.r_[q[-14:],q,q[:14]],ker,'valid'); low=wrap(np.array([np.median(np.take(low,range(i-6,i+7),mode='wrap')) for i in range(n)]))+.002
    def on(a,z,off):
        i=np.mod(a/(2*np.pi)*n,n); i0=np.floor(i).astype(int)%n; f=i-np.floor(i); s=lambda j,z_: np.array([np.interp(-zz,-zs[~np.isnan(R[q])],R[q][~np.isnan(R[q])]) for q,zz in zip(j,z_)]); r=s(i0,z)*(1-f)+s((i0+1)%n,z)*f+off; return np.stack([c[0]+np.cos(a)*r,c[1]+np.sin(a)*r,z],1)
    P=[];Q=[];k=0
    def strip(a0,a1,m,z0,z1,off,closed=False):
        nonlocal k; a=np.linspace(a0,a1,m,endpoint=not closed); b=np.interp(np.mod(a,2*np.pi),np.r_[th,2*np.pi],np.r_[low,low[0]]); rows=[(0.,-.0012),(.02,off),(.35,off+.0003),(.65,off+.0003),(.98,off),(1.,-.0012)]
        for u,o in rows: P.append(on(a,b+z0+(z1-z0)*u,np.full(m,o)))
        for j in range(5):
            for i in range(m if closed else m-1): Q.append((k+j*m+i,k+j*m+(i+1)%m,k+(j+1)*m+(i+1)%m,k+(j+1)*m+i))
        k+=6*m
    strip(0,2*np.pi,n,0.,height,.0016,True); s0=.35; strip(s0-.24,s0+.24,14,.0025,height-.0025,.0034); strip(s0-.045,s0+.045,5,.0010,height-.0010,.0050)          # band, bow and its knot on the wearer's left
    me=bpy.data.meshes.new(name+'_band'); me.from_pydata([tuple(p) for p in np.concatenate(P)],[],Q); me.polygons.foreach_set('use_smooth',np.ones(len(Q),bool)); m,t=material('hat_ribbon'); w=t('TexWave',{'Vector':OBJ(t),'Scale':260.}); w.wave_type='BANDS'; w.bands_direction='Z'; t.surf(t('BsdfPrincipled',{'Base Color':(.022,.022,.026,1),'Roughness':.62,'Sheen Weight':.3,'Normal':t('Bump',{'Height':w.outputs[1],'Strength':.35,'Distance':.0006})})); me.materials.append(m); o=bpy.data.objects.new(name+'_band_f',me); coll.objects.link(o); print('  hat band',name,'lowest line',round(float(low.min()),3),round(float(low.max()),3)); return o
