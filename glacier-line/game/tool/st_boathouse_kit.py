"""what the old boathouse is made of: boards and beams that carry strips of photographed planks, turned and hammered metal, and the materials for both. Imported by st_boathouse.py (only in Blender)"""
from st_lib import *
import bmesh
G=np.random.default_rng(1951)
# pictures of wood: size in metres, along which side the grain runs (0 = across the picture, 1 = upright), where its planks begin and end
WOOD=dict(rough_wood=(1.0,1,None),weathered_planks=(2.0,1,(.061,.167,.279,.393,.504,.616,.729,.841,.95,1.061)),old_planks_02=(2.0,1,(.021,.163,.313,.456,.597,.739,.88,1.021)),brown_planks_03=(2.0,1,(.001,.123,.243,.35,.458,.561,.663,.775,.885,1.001)),
          green_rough_planks=(1.5,0,(-.051,.156,.331,.54,.745,.949)),wood_peeling_paint_weathered=(.76,0,None),brown_planks_09=(2.0,0,(.062,.214)))
def unit(v): v=np.asarray(v,float); return v/np.linalg.norm(v)
def wob(l,k,amp,n=3):
    """smooth random curves: len(l) x k"""
    o=np.zeros((len(l),k))
    for i in range(n): f=G.uniform(.25,.9)*2.1**i; o+=np.sin(l[:,None]*f*6.283+G.uniform(0,6.283,k)[None])*G.normal(0,1,k)[None]/2.1**i
    return o*amp
class PK:
    """a kit for wood: every piece has its own strip of a photograph. slots: number of the material -> name of its picture"""
    def __init__(s,slots): s.slots=slots; s.V=[];s.F=[];s.T=[];s.M=[];s.A=[];s.C=[];s.W=[];s.D=[];s.n=0
    def add(s,v,f,uv,m,a=None,cav=.5,wet=0.,cr=0.):
        """f: (n,4) corners (a triangle has its last corner twice), uv: (n,4,2)"""
        v=np.asarray(v,float).reshape(-1,3); f=np.asarray(f,int); k=len(v); full=lambda x:np.broadcast_to(np.asarray(x,float),k).copy(); s.V.append(v); s.F.append(f+s.n); s.T.append(np.asarray(uv,float)); s.M.append(np.full(len(f),m)); s.A.append(full(G.random() if a is None else a)); s.C.append(full(cav)); s.W.append(full(wet)); s.D.append(full(cr)); s.n+=k; return s
    def strip(s,m,w):
        """a start in the picture for a side of the width w: function (metres along, metres across) -> uv"""
        size,ax,pl=WOOD[s.slots[m]]; l0=G.random(); fl=-1 if G.random()<.5 else 1; fa=-1 if G.random()<.5 else 1
        if pl is None: c0=G.random(); k=1/size
        else:
            q=[(a+.006,b-.006) for a,b in zip(pl[:-1],pl[1:])]; r=[p for p in q if (p[1]-p[0])*size>=w] or q; a,b=r[G.integers(len(r))]; k=min(1/size,(b-a)/w); c0=a+G.uniform(0,max(b-a-k*w,0)); c0=c0 if fa>0 else c0+k*w
        two=lambda x,y:np.stack(np.broadcast_arrays(np.asarray(x,float),np.asarray(y,float)),-1); return (lambda l,c:two(c0+fa*k*np.asarray(c,float),l0+fl*np.asarray(l,float)/size)) if ax==1 else (lambda l,c:two(l0+fl*np.asarray(l,float)/size,c0+fa*k*np.asarray(c,float)))
    def bar(s,p0,p1,w,t,n,m=0,bev=.003,seg=.30,rough=.0008,bow=.002,a=None,wet=0.,cr=0.,cut=None,mid=0,worn=.80,taper=None,free=None):
        """a board or a beam from p0 to p1 (middle of its section): w wide, t thick along the direction n. rough: how crooked its sides are, bow: how far it is bent, cut: (f0,f1) functions of -1..1 across: how much longer it is there at the start and at the end; taper: width at the end / at the start; free(l 0..1) -> place added to the middle line; wet, cr: numbers or functions of places"""
        p0,p1=np.asarray(p0,float),np.asarray(p1,float); L=np.linalg.norm(p1-p0); d=(p1-p0)/L; n=np.asarray(n,float); n=unit(n-d*(n@d)); q=np.cross(d,n); b=min(bev,w*.45,t*.45); hw,ht=w/2,t/2; k=max(int(np.ceil(L/seg)),1); l=np.linspace(0,L,k+1)
        nm=mid if mid else (1 if w>.16 else 0); xs=lambda e:np.linspace(-(hw-b),hw-b,nm+2)*e; nt=1 if t>.09 else 0; ts=lambda e:np.linspace(-(ht-b),ht-b,nt+2)*e; R=[(x,ht,0) for x in xs(1)]; r2=b*.293
        R+=[(hw-r2,ht-r2,1)]+[(hw,y,1) for y in ts(-1)]+[(hw-r2,-ht+r2,2)]+[(x,-ht,2) for x in xs(-1)]+[(-hw+r2,-ht+r2,3)]+[(-hw,y,3) for y in ts(1)]+[(-hw+r2,ht-r2,0)]; R=np.array(R); M=len(R); sd=R[:,2].astype(int); xy=R[:,:2]
        per=np.r_[0,np.cumsum(np.linalg.norm(np.roll(xy,-1,0)-xy,axis=1))]
        J=np.stack([xy[:,0]+0*l[:,None],xy[:,1]+0*l[:,None]],-1)
        if taper is not None: J=J*(1+(taper-1)*(l/L))[:,None,None]
        if rough:
            e=wob(l/max(L,.5)*max(L,.5),M,rough); e=(e+np.roll(e,1,1)+np.roll(e,-1,1))/2; J[...,1]+=e*np.sign(xy[:,1]); e=wob(l,M,rough); J[...,0]+=(e+np.roll(e,1,1)+np.roll(e,-1,1))/2*np.sign(xy[:,0]); tw=wob(l,1,rough*.6/max(hw,.03),2)[:,0]; c_,s_=np.cos(tw),np.sin(tw); J=np.stack([J[...,0]*c_[:,None]-J[...,1]*s_[:,None],J[...,0]*s_[:,None]+J[...,1]*c_[:,None]],-1)
        u=l/L; ph=G.uniform(-1,1,2); be=bow*(np.sin(np.pi*u)[:,None]*ph[None]+.3*np.sin(2*np.pi*u+ph[0]*3)[:,None]*ph[None,::-1]); al=np.repeat(l[:,None],M,1)
        if cut:
            for i,f in((0,cut[0]),(k,cut[1])):
                if f is not None: al[i]+=np.array([f(np.clip(x/hw,-1,1)) for x in xy[:,0]])*(1 if i else -1)
        X=p0+al[...,None]*d+(J[...,0]+be[:,None,0]*.6)[...,None]*q+(J[...,1]+be[:,None,1])[...,None]*n
        if free is not None: X=X+np.array([free(x) for x in u])[:,None,:]
        # rounded ends: a smaller ring beyond the last one, then the end grain
        c0=X[0].mean(0),X[-1].mean(0); E0,E1=X[0]+(c0[0]-X[0])*min(b/ht,.5)*.6-d*0,X[-1]+(c0[1]-X[-1])*min(b/ht,.5)*.6; X[0]=X[0]+d*b*.7; X[-1]=X[-1]-d*b*.7; V=np.concatenate([X.reshape(-1,3),E0,E1,E0.mean(0)[None],E1.mean(0)[None]]); F=[];T=[]; jn=(np.arange(M)+1)%M; ii=np.arange(k)[:,None]; jj=np.arange(M)[None]
        F.append(np.stack([ii*M+jj,ii*M+jn[None],(ii+1)*M+jn[None],(ii+1)*M+jj],-1).reshape(-1,4)); st=[s.strip(m,(w if z%2==0 else t)+2*b) for z in range(4)]; pf=[per[np.flatnonzero(sd==z)[0]] if z else per[-1]-per[1]*0 for z in range(4)]; tx=np.zeros((k,M,4,2))
        for j in range(M):
            z=sd[j]; base=per[np.flatnonzero(sd==z)[0]] if z else 0.; c=per[j]-base; e=per[j+1]-base
            if z==0 and j==M-1: c,e=-(per[M]-per[M-1]),0.
            f=st[z]; tx[:,j,0]=f(al[:-1,j],c); tx[:,j,1]=f(al[:-1,jn[j]],e); tx[:,j,2]=f(al[1:,jn[j]],e); tx[:,j,3]=f(al[1:,j],c)
        T.append(tx.reshape(-1,4,2)); a0=(k+1)*M; ff=s.strip(m,t); g_=lambda P:ff(P[:,0]*.35,P[:,1]+ht)
        for r_,e0,cc,fl in((0,a0,a0+2*M,0),(k*M,a0+M,a0+2*M+1,1)):
            j=np.arange(M); o=np.stack([r_+j,e0+j,e0+jn,r_+jn],1) if not fl else np.stack([r_+j,r_+jn,e0+jn,e0+j],1); c2=np.stack([e0+j,np.full(M,cc),np.full(M,cc),e0+jn],1) if not fl else np.stack([e0+j,e0+jn,np.full(M,cc),np.full(M,cc)],1); c2=c2 if fl else np.stack([e0+jn,e0+j,np.full(M,cc),np.full(M,cc)],1); q0=g_(xy); q1=g_(xy*.96); qc=np.broadcast_to(g_(xy.mean(0)[None]),(M,2))
            F.append(o); T.append(np.stack([q0,q1,q1[jn],q0[jn]],1) if not fl else np.stack([q0,q0[jn],q1[jn],q1],1)); F.append(c2); T.append(np.stack([q1[jn],q1,qc,qc],1) if not fl else np.stack([q1,q1[jn],qc,qc],1))
        cav=np.full((k+1,M),.5); co=(np.abs(np.abs(xy[:,0])-(hw-r2))<1e-6)&(np.abs(np.abs(xy[:,1])-(ht-r2))<1e-6); cav[:,co]=worn; cv=np.r_[cav.ravel(),np.full(2*M,.30),.28,.28]; val=lambda x:x if np.ndim(x)==0 and not callable(x) else np.array([x(p) for p in V]) if callable(x) else x
        return s.add(V,np.concatenate(F),np.concatenate(T),m,a,cv,val(wet),val(cr))
    def pole(s,p0,p1,r0,r1=None,m=0,n=20,seg=.25,rough=.0006,bow=.004,a=None,wet=0.,cr=0.,prof=None,round_=.004,free=None):
        """round wood: a log, a handle, an oar. prof: radius times a function of 0..1 along"""
        p0,p1=np.asarray(p0,float),np.asarray(p1,float); r1=r0 if r1 is None else r1; L=np.linalg.norm(p1-p0); d=(p1-p0)/L; u=unit(np.cross(d,[0,0,1.] if abs(d[2])<.9 else [1.,0,0])); w=np.cross(d,u); k=max(int(np.ceil(L/seg)),2); l=np.linspace(0,L,k+1); t=np.arange(n)*2*np.pi/n; r=r0+(r1-r0)*l/L; r=r*(np.array([prof(x) for x in l/L]) if prof else 1.); f=1+wob(l,n,rough/max(r0,.005)) if rough else np.ones((k+1,n)); f=(f+np.roll(f,1,1)+np.roll(f,-1,1))/3; ph=G.uniform(-1,1,2); be=bow*np.sin(np.pi*l/L)[:,None]*ph[None]
        X=p0+l[:,None,None]*d+((np.cos(t)[None]*r[:,None]*f)+be[:,:1])[...,None]*u+((np.sin(t)[None]*r[:,None]*f)+be[:,1:])[...,None]*w
        if free is not None: X=X+np.array([free(x) for x in l/L])[:,None,:]
        c0,c1=X[0].mean(0),X[-1].mean(0); E0,E1=X[0]+(c0-X[0])*min(round_/max(r[0],1e-4),.6),X[-1]+(c1-X[-1])*min(round_/max(r[-1],1e-4),.6); X[0]+=d*round_; X[-1]-=d*round_; V=np.concatenate([X.reshape(-1,3),E0,E1,E0.mean(0)[None],E1.mean(0)[None]]); jn=(np.arange(n)+1)%n; ii=np.arange(k)[:,None]; jj=np.arange(n)[None]; F=[np.stack([ii*n+jj,ii*n+jn[None],(ii+1)*n+jn[None],(ii+1)*n+jj],-1).reshape(-1,4)]; st=s.strip(m,2*np.pi*max(r0,r1)); arc=np.arange(n+1)*2*np.pi/n*(r0+r1)/2; tx=np.zeros((k,n,4,2))
        for j in range(n): tx[:,j,0]=st(l[:-1],arc[j]); tx[:,j,1]=st(l[:-1],arc[j+1]); tx[:,j,2]=st(l[1:],arc[j+1]); tx[:,j,3]=st(l[1:],arc[j])
        T=[tx.reshape(-1,4,2)]; a0=(k+1)*n; j=np.arange(n); g_=lambda rr:st(np.cos(t)*rr*.35,np.sin(t)*rr+rr); q0,q1=g_(r0),g_(r0*.9); qc=np.broadcast_to(st(np.zeros(1),np.full(1,r0)),(n,2))
        F+=[np.stack([a0+jn,a0+j,np.full(n,a0+2*n),np.full(n,a0+2*n)],1),np.stack([a0+j,a0+jn,jn,j],1),np.stack([a0+n+j,a0+n+jn,np.full(n,a0+2*n+1),np.full(n,a0+2*n+1)],1),np.stack([k*n+j,k*n+jn,a0+n+jn,a0+n+j],1)]; T+=[np.stack([q1[jn],q1,qc,qc],1),np.stack([q1,q1[jn],q0[jn],q0],1),np.stack([q1,q1[jn],qc,qc],1),np.stack([q0,q0[jn],q1[jn],q1],1)]
        cv=np.r_[np.full(a0,.5),np.full(2*n,.30),.28,.28]; val=lambda x:np.array([x(p) for p in V]) if callable(x) else x
        return s.add(V,np.concatenate(F),np.concatenate(T),m,a,cv,val(wet),val(cr))
    def sheet(s,X,m=0,a=None,axis=0,cav=.5,wet=0.,cr=0.,flip=False,size=None):
        """a bent surface of wood from a grid of points; axis: along which of the two directions the grain runs"""
        X=np.asarray(X,float); ny,nx=X.shape[:2]; du=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X[ny//2],axis=0),axis=1))]; dv=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X[:,nx//2],axis=0),axis=1))]; UU,VV=np.meshgrid(du,dv); st=s.strip(m,dv[-1] if axis==0 else du[-1]); uv=st(UU,VV) if axis==0 else st(VV,UU); i=np.arange(nx*ny).reshape(ny,nx); f=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4); f=f[:,::-1] if flip else f; r=lambda q:np.ravel(np.broadcast_to(q,(ny,nx))); return s.add(X.reshape(-1,3),f,uv.reshape(-1,2)[f],m,a,r(cav),r(wet),r(cr))
def emit(c,name,v,f,mats,mi=None,uv=None,attrs=None,normals=None,crease=48.):
    """a mesh in the model c. f: quads (last corner twice = triangle) or triangles. Its normals lean to the larger faces, so that rounded edges shine as they should and flat sides stay flat"""
    v=np.asarray(v,np.float64); f=np.asarray(f,int); tri=np.zeros(len(f),bool) if f.shape[1]==3 else (f[:,3]==f[:,2]); keep=np.ones(f.shape,bool)
    if f.shape[1]==4: keep[tri,3]=False
    cnt=keep.sum(1); lp=f[keep].astype(np.int32); st=np.r_[0,np.cumsum(cnt)[:-1]].astype(np.int32); me=bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co',v.astype(np.float32).ravel()); me.loops.add(len(lp)); me.loops.foreach_set('vertex_index',lp); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',st)
    if mi is not None: me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    me.update(calc_edges=True)
    if uv is not None: me.uv_layers.new(name='UVMap').uv.foreach_set('vector',np.asarray(uv,np.float32)[keep].ravel())
    for k,a in (attrs or {}).items(): me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',np.asarray(a,np.float32))
    me.shade_smooth()
    if normals is not None: me.normals_split_custom_set_from_vertices(np.asarray(normals,float).tolist())
    else:
        a,b,cc=v[f[:,0]],v[f[:,1]],v[f[:,2]]; d=v[f[:,-1]]; fn=np.cross(cc-a,d-b) if f.shape[1]==4 else np.cross(b-a,cc-a); fn=np.where(tri[:,None],np.cross(b-a,cc-a),fn); l=np.linalg.norm(fn,axis=1,keepdims=True); un=fn/np.maximum(l,1e-14); vn=np.zeros_like(v); [np.add.at(vn,f[keep[:,j],j],fn[keep[:,j]]) for j in range(f.shape[1])]; vn/=np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-14); fl=np.repeat(np.arange(len(f)),cnt); ln=vn[lp]; bad=(ln*un[fl]).sum(1)<math.cos(math.radians(crease)); ln=np.where(bad[:,None],un[fl],ln); me.normals_split_custom_set(ln.tolist())
    for m in (mats if isinstance(mats,(list,tuple)) else [mats]): me.materials.append(m)
    o=bpy.data.objects.new(name,me); c.objects.link(o); return o
def puk(c,name,K,mats,crease=48.):
    """a kit of wood into the model"""
    if K.n: return emit(c,name,np.concatenate(K.V),np.concatenate(K.F),mats,np.concatenate(K.M),np.concatenate(K.T),dict(a=np.concatenate(K.A),cav=np.concatenate(K.C),wet=np.concatenate(K.W),cr=np.concatenate(K.D)),crease=crease)
def pum(c,name,K,mats,crease=42.,wet=None,cav=None):
    """a kit of metal (geo.Kit) into the model, with rounded edges that shine; wet/cav: functions of the places -> numbers"""
    d=K.arrays(); v=d['v'].astype(float); at=dict(a=d['a'])
    if wet is not None: at['wet']=wet(v)
    if cav is not None: at['cav']=cav(v)
    return emit(c,name,v,d['q'],mats,d['m'],None,at,crease=crease)
# ---- materials
def pic(t,name,kind,uv):
    f=[p for p in glob.glob(f'{A}textures/{name}/{name}_*') if p.rsplit('_',1)[1].split('.')[0].lower() in {'diff':('diffuse','diff'),'rough':('rough',),'disp':('displacement','disp')}.get(kind,()) or (kind=='nor' and '_nor_gl.' in p)][0]; n=t('TexImage',{0:uv}); n.image=bpy.data.images.load(f,check_existing=True); n.image.colorspace_settings.name='sRGB' if kind=='diff' else 'Non-Color'; return n.outputs[0]
def wood(name,picture='rough_wood',tint=(1.,1.,1.),sat=.8,val=1.,tone=.22,dirt=.5,dust=0.,moss=0.,rough=(.62,.95),bump=1.,spec=.28,worn=.35,wornc=(.30,.23,.16),grey=0.,rain=None):
    """old wood. a: which board; cav: below .5 dirt, above .5 rubbed edges; wet: how much moss and algae; cr: damp or oily, dark and shining; rain=(z0,z1): below z0 the rain has made it silver grey, above z1 it stays nearly black"""
    m,t=material(name); uv=t('UVMap',uv_map='UVMap').outputs[0]; size,ax,_=WOOD[picture]; g=t('NewGeometry'); P=g.outputs['Position']; nz=t('SeparateXYZ',{0:g.outputs['Normal']}).outputs[2]; a,cav,wet,cr=(ATT(t,k) for k in('a','cav','wet','cr'))
    N=lambda s,d=5.,r=.6,v=None:noise(t,P if v is None else v,s,d,r)
    c=t('HueSaturation',{'Saturation':sat,'Value':val,'Color':pic(t,picture,'diff',uv)}).outputs[0]; c=t.mix(1,c,tuple(tint),'MULTIPLY'); f1=t.math('FRACT',t.math('MULTIPLY',a,7.313)); c=t.mix(1,c,t.ramp(a,[(0,1-tone),(1,1+tone)]),'MULTIPLY'); c=t.mix(1,c,t.ramp(f1,[(0,(1.10,.99,.88)),(.5,(1.,1.,1.)),(1,(.92,1.,1.07))]),'MULTIPLY')
    fib=t('Mapping',{0:uv,3:(size*620.,size*16.,1.) if ax==1 else (size*16.,size*620.,1.)}); fi=N(1.,3.,.6,fib); c=t.mix(1,c,t.ramp(fi,[(.30,.80),(.70,1.17)]),'MULTIPLY')                             # single fibres, for the eye that comes close
    n1,n2=N(1.1,6.,.62),N(7.,6.,.66)
    out=bool(rain or moss); R=1. if rain else 0.; rain=rain or (0.,1.)                # only two builds: the one for rooms has dust, the one for outside rain and moss; what a wood does not have gets the strength 0
    c=t.mix(t.math('MULTIPLY',t.ramp(n1,[(.38,0),(.62,1)]),grey),c,t.mix(1,t('RGBToBW',{0:c}).outputs[0],(1.30,1.30,1.28),'MULTIPLY'))
    if out:
        h=t.math('ADD',t.math('DIVIDE',t.math('SUBTRACT',t('SeparateXYZ',{0:P}).outputs[2],rain[0]),rain[1]-rain[0]),t.math('ADD',t.math('MULTIPLY',t.math('SUBTRACT',n1,.5),1.5),t.math('MULTIPLY',t.math('SUBTRACT',a,.5),.8))); run=t.math('SUBTRACT',N(1.,5.,.62,t('Mapping',{0:P,3:(9.,9.,.35)})),.5); c=t.mix(t.ramp(t.math('ADD',h,t.math('MULTIPLY',run,.9)),[(.0,.62*R),(.55,0)]),c,t.mix(1,t('RGBToBW',{0:c}).outputs[0],(1.62,1.60,1.54),'MULTIPLY')); c=t.mix(t.ramp(t.math('ADD',h,t.math('MULTIPLY',run,1.2)),[(.55,0),(1.25,.62*R)]),c,t.mix(1,c,(.34,.30,.27),'MULTIPLY'))
    c=t.mix(1,c,t.ramp(n1,[(.28,.70),(.70,1.14)]),'MULTIPLY'); low=t.ramp(cav,[(.18,1),(.5,0)]); d=t.math('ADD',t.math('MULTIPLY',low,.75),t.math('MULTIPLY',t.ramp(n2,[(.46,0),(.74,1)]),dirt)); c=t.mix(d,c,(.022,.018,.014))
    ed=t.math('MULTIPLY',t.math('MULTIPLY',t.ramp(cav,[(.55,0),(.95,1)]),t.ramp(n2,[(.36,.15),(.62,1)])),worn); c=t.mix(ed,c,tuple(wornc))
    ro=t.ramp(t('SeparateColor',{0:pic(t,picture,'rough',uv)}).outputs[0],[(.15,rough[0]),(.95,rough[1])]); up=t.ramp(nz,[(.70,0),(.96,1)])
    if not out: du=t.math('MULTIPLY',t.math('MULTIPLY',up,t.ramp(t.math('ADD',t.math('MULTIPLY',n1,.6),t.math('MULTIPLY',n2,.4)),[(.30,.35),(.62,1)])),t.math('MULTIPLY',dust,t.math('SUBTRACT',1.,cr,clamp=True)),clamp=True); c=t.mix(du,c,(.215,.190,.155)); ro=t.mix(du,ro,.96)
    dm=t.math('MULTIPLY',cr,t.ramp(t.math('ADD',cr,t.math('MULTIPLY',t.math('SUBTRACT',n1,.5),1.5)),[(.30,.25),(.62,1)])); c=t.mix(dm,c,t.mix(1,c,(.34,.33,.31),'MULTIPLY')); ro=t.mix(dm,ro,.34)
    if out: mk=t.math('MULTIPLY',t.ramp(t.math('ADD',wet,t.math('MULTIPLY',t.math('SUBTRACT',n2,.5),1.1)),[(.42,0),(.62,1)]),moss); gr=t.mix(1,t('HueSaturation',{'Saturation':.66,'Value':.78,'Color':tex(t,'moss_wood','diff',P,1.7,True)}).outputs[0],t.mix(n1,(.40,.46,.38),(.80,.76,.60)),'MULTIPLY'); gr=t.mix(t.math('MULTIPLY',t.ramp(N(2.7,6.,.64),[(.42,0),(.60,1)]),.72),gr,(.024,.026,.017)); c=t.mix(mk,c,gr); ro=t.mix(mk,ro,.95)
    nm=t('NormalMap',{'Strength':bump,'Color':pic(t,picture,'nor',uv)}); hh=t.math('ADD',t.math('MULTIPLY',fi,.5),t.math('MULTIPLY',mk,t.math('MULTIPLY',n2,9.)) if out else 0.); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':ro,'Specular IOR Level':spec,'Normal':t('Bump',{'Height':hh,'Strength':.55,'Distance':.0011,'Normal':nm})})); return m
def stone(name,wash=0.,moss=.5,damp=.0,line=1.,dirt=.6,joint=.9,soot=0.,z0=1.0):
    """lime stone and mortar in one skin. sid: which stone, a: stone (1) or mortar (0), cav: how deep it lies, wet: moss and algae. wash: what is left of the lime paint; line: height of the damp above z0; joint: how dark the joints are"""
    m,t=material(name); g=t('NewGeometry'); P=g.outputs['Position']; nz=t('SeparateXYZ',{0:g.outputs['Normal']}).outputs[2]; z=t('SeparateXYZ',{0:P}).outputs[2]; sid,a,cav,wet=(ATT(t,k) for k in('sid','a','cav','wet')); N=lambda s,d=5.,r=.6,v=None:noise(t,P if v is None else v,s,d,r); fr=lambda k:t.math('FRACT',t.math('MULTIPLY',sid,k))
    v=t('VectorMath',{0:P,1:t('CombineXYZ',{0:t.math('MULTIPLY',sid,1.37),1:t.math('MULTIPLY',sid,.73),2:t.math('MULTIPLY',sid,.41)})},operation='ADD').outputs[0]
    c=t.mix(t.ramp(fr(.61803),[(.35,0),(.75,1)]),tex(t,'rock_boulder_dry','diff',v,.95,True),tex(t,'worn_rock_natural_01','diff',v,1.1,True)); c=t('HueSaturation',{'Saturation':.42,'Value':t.math('ADD',.50,t.math('MULTIPLY',fr(.3217),.50)),'Color':c}).outputs[0]; c=t.mix(1,c,t.ramp(fr(.447),[(0,(.88,.93,.98)),(.35,(.97,.99,1.0)),(.62,(1.03,1.,.94)),(.84,(1.08,1.0,.87)),(.95,(1.10,.95,.80)),(1,(.72,.74,.76))]),'MULTIPLY')
    n1,n2,n3=N(.9,6.,.62),N(6.,6.,.66),N(38.,4.,.62); c=t.mix(1,c,t.ramp(N(24.,4.,.7,v),[(.3,.82),(.7,1.14)]),'MULTIPLY')
    mo=t.mix(t.ramp(n2,[(.3,0),(.7,1)]),(.205,.180,.140),(.375,.340,.275)); mo=t.mix(t.math('MULTIPLY',t.ramp(n3,[(.52,0),(.66,1)]),.55),mo,(.46,.42,.35)); k=t.ramp(t.math('ADD',a,t.math('MULTIPLY',t.math('SUBTRACT',n3,.5),.7)),[(.42,0),(.60,1)]); c=t.mix(k,mo,c); ro=.93
    if 1:                                                                          # lime paint: it holds in the hollows and falls off where stones stand out and where it is damp
        w=t.math('ADD',t.math('MULTIPLY',n1,.9),t.math('ADD',t.math('MULTIPLY',n2,.55),t.math('MULTIPLY',cav,.42))); w=t.math('ADD',w,t.math('MULTIPLY',t.ramp(t.math('ADD',z,-z0),[(.0,-.0),(.9,1)]),.26)); w=t.ramp(w,[(1.21-wash*.42,0),(1.25-wash*.42,1. if wash else 0.)]); lw=t.mix(t.ramp(n2,[(.32,0),(.68,1)]),(.40,.365,.295),(.585,.555,.480)); lw=t.mix(1,lw,t.ramp(N(2.3,6.,.62),[(.30,.66),(.62,1.05)]),'MULTIPLY'); c=t.mix(w,c,lw)
    run=N(1.,6.,.62,t('Mapping',{0:P,3:(3.1,3.1,.16)})); c=t.mix(t.math('MULTIPLY',t.ramp(run,[(.50,0),(.70,1)]),dirt),c,t.mix(1,c,(.30,.27,.22),'MULTIPLY')); c=t.mix(t.math('MULTIPLY',t.math('MULTIPLY',t.ramp(cav,[(.55,0),(.95,1)]),dirt*joint),t.ramp(n2,[(.40,0. if wash else 1.),(.62,1)])),c,(.050,.042,.032))
    dp=t.math('MULTIPLY',t.ramp(t.math('ADD',t.math('DIVIDE',t.math('ADD',z,-z0),line),t.math('MULTIPLY',t.math('SUBTRACT',n1,.5),1.3)),[(.05,1),(.75,0)]),damp); c=t.mix(dp,c,t.mix(1,c,(.42,.43,.38),'MULTIPLY')); ro=t.mix(dp,ro,.58)
    if 1:
        up=t.math('MULTIPLY',t.ramp(nz,[(.05,0),(.7,1)]),.42); mk=t.math('MULTIPLY',t.ramp(t.math('ADD',t.math('ADD',wet,up),t.math('MULTIPLY',t.math('SUBTRACT',n2,.5),1.25)),[(.48,0),(.68,1)]),0. if soot else moss); c=t.mix(mk,c,t.mix(1,t('HueSaturation',{'Saturation':.72,'Value':.86,'Color':tex(t,'moss_wood','diff',P,1.4,True)}).outputs[0],t.mix(n1,(.36,.40,.32),(.78,.72,.55)),'MULTIPLY')); li=t.math('MULTIPLY',t.ramp(N(11.,5.,.68),[(.57,0),(.64,1)]),t.math('MULTIPLY',k,0. if soot else .55)); c=t.mix(li,c,t.mix(n3,(.42,.42,.37),(.62,.60,.52))); c=t.mix(t.math('MULTIPLY',t.math('MULTIPLY',wet,soot),t.ramp(n1,[(.25,.55),(.6,1)])),c,(.016,.014,.012))
    h=t.math('ADD',t.math('MULTIPLY',t.mix(.5,tex(t,'rock_boulder_dry','disp',v,.95,True),tex(t,'worn_rock_natural_01','disp',v,1.1,True)),k),t.math('ADD',t.math('MULTIPLY',n3,.22),t.math('MULTIPLY',N(150.,3.,.6),.10))); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':ro,'Specular IOR Level':.26,'Normal':t('Bump',{'Height':h,'Strength':.85,'Distance':.016})})); return m
def metal(name,col,rust=.35,rough=.42,bare=0.,dust=0.,grease=0.,chip=(.09,.08,.075),scale=1.1,coat=0.,spec=.5,bumpy=1.):
    """painted or bare iron that has stood for decades: a photograph of flaking paint says where the rust sits. a: moves the pattern, cav: above .5 rubbed bare, below .5 dirt, wet: oil and grease"""
    m,t=material(name); g=t('NewGeometry'); P=g.outputs['Position']; nz=t('SeparateXYZ',{0:g.outputs['Normal']}).outputs[2]; a=ATT(t,'a'); cav,wet=ATT(t,'cav'),ATT(t,'wet'); v=t('VectorMath',{0:P,1:t('CombineXYZ',{0:t.math('MULTIPLY',a,13.),1:t.math('MULTIPLY',a,7.),2:t.math('MULTIPLY',a,29.)})},operation='ADD').outputs[0]; N=lambda s,d=5.,r=.6:noise(t,v,s,d,r)
    f=tex(t,'rusty_metal_04','diff',v,1/scale,True); q=t('SeparateColor',{0:f}); d=t.math('SUBTRACT',q.outputs[0],q.outputs[2]); n1,n2,n3=N(3.1,6.,.62),N(26.,5.,.64),N(150.,3.,.62); run=noise(t,t('Mapping',{0:v,3:(17.,17.,1.5)}),1.,5.,.62); ed=t.ramp(cav,[(.56,0),(.92,1)]); z0=lambda x:t.math('SUBTRACT',x,.5)
    th=t.math('ADD',t.math('ADD',t.math('ADD',t.math('MULTIPLY',d,1.6),t.math('MULTIPLY',z0(n1),1.2)),t.math('MULTIPLY',z0(n2),.55)),rust-.50); k=t.ramp(th,[(.17,0),(.26,1)]); ru=t.mix(1,tex(t,'rust_coarse_01','diff',v,1/.55,True),t.ramp(n2,[(.3,(.50,.42,.36)),(.7,(1.10,.96,.86))]),'MULTIPLY')
    pa=t.mix(1,tuple(col),t.ramp(n1,[(.28,.66),(.72,1.22)]),'MULTIPLY'); pa=t.mix(t.math('MULTIPLY',t.ramp(n2,[(.46,0),(.72,1)]),.45),pa,tuple(x*.42 for x in col)); pa=t.mix(1,pa,t.ramp(run,[(.34,1.06),(.62,.58)]),'MULTIPLY')                                                        # streaks of old oil and water
    rs=rust>-.4; pa=t.mix(t.math('MULTIPLY',t.ramp(th,[(-.12,0),(.18,1)]),.55 if rs else 0.),pa,t.mix(1,pa,(1.45,.92,.55),'MULTIPLY'))                     # the paint turns brown round the rust
    sp=t.ramp(t.math('ADD',t.math('ADD',t.math('MULTIPLY',n2,.62),t.math('MULTIPLY',n3,.38)),t.math('ADD',t.math('MULTIPLY',z0(n1),.42),t.math('ADD',t.math('MULTIPLY',ed,.17),min(max(rust,-1.),1.)*.13-.05))),[(.605,0),(.625,1)]); fl=t.math('MAXIMUM',sp,t.math('MULTIPLY',ed,t.ramp(n2,[(.40,0),(.56,1)]))); pa=t.mix(fl,pa,t.mix(t.ramp(n3,[(.42,0),(.60,1)]),tuple(chip),t.mix(.5 if rs else 1.,ru,tuple(chip) if rs else tuple(x*.8 for x in chip))))        # where it has come off
    c=t.mix(k,pa,ru); ro=t.mix(k,t.math('ADD',rough,t.math('ADD',t.math('MULTIPLY',z0(n2),.34),t.math('MULTIPLY',z0(n1),.40))),.90); me=t.math('MULTIPLY',t.math('SUBTRACT',1.,k),t.math('MAXIMUM',t.math('MULTIPLY',t.ramp(n1,[(.36,1.),(.70,.62)]),bare),t.math('MULTIPLY',t.math('MULTIPLY',ed,fl),.8)))
    c=t.mix(t.math('MULTIPLY',t.ramp(cav,[(.12,1),(.5,0)]),.85),c,(.020,.017,.014)); og=t.math('MULTIPLY',t.math('ADD',wet,grease,clamp=True),t.ramp(t.math('ADD',t.math('MULTIPLY',N(5.5,6.,.65),.6),t.math('MULTIPLY',run,.4)),[(.38,0),(.56,1)]),clamp=True); c=t.mix(t.math('MULTIPLY',og,.90),c,(.011,.009,.007)); ro=t.mix(og,ro,.27); me=t.math('MULTIPLY',me,t.math('SUBTRACT',1.,og))
    du=t.math('MULTIPLY',t.math('ADD',t.math('MULTIPLY',t.ramp(nz,[(.45,0),(.93,1)]),t.ramp(t.math('ADD',t.math('MULTIPLY',n1,.6),t.math('MULTIPLY',n2,.4)),[(.34,.30),(.60,1)])),t.math('MULTIPLY',t.ramp(n1,[(.40,0),(.75,1)]),.16)),dust,clamp=True); c=t.mix(du,c,(.200,.176,.142)); ro=t.mix(du,ro,.96); me=t.math('MULTIPLY',me,t.math('SUBTRACT',1.,du))
    h=t.math('ADD',t.math('MULTIPLY',k,t.math('ADD',.35,t.math('MULTIPLY',n2,.9))),t.math('ADD',t.math('MULTIPLY',n2,.16*bumpy),t.math('ADD',t.math('MULTIPLY',n1,.20),t.math('MULTIPLY',fl,-.18)))); t.surf(t('BsdfPrincipled',{'Base Color':c,'Metallic':me,'Roughness':ro,'Specular IOR Level':spec,'Normal':t('Bump',{'Height':h,'Strength':.75,'Distance':.0014})})); return m
def mossy(name,dark=(.40,.43,.33),light=(.98,.92,.62)):
    """moss: olive in the hollows, some of it dry and brown"""
    m,t=material(name); P=t('NewGeometry').outputs['Position']; a=ATT(t,'a'); n1,n2=noise(t,P,9.,5.,.62),noise(t,P,150.,4.,.65); g=t('HueSaturation',{'Saturation':.68,'Value':.80,'Color':tex(t,'moss_wood','diff',P,2.3,True)}).outputs[0]; k=t.math('ADD',t.math('MULTIPLY',a,.55),t.math('MULTIPLY',n1,.45))
    c=t.mix(1,g,t.mix(k,tuple(dark),tuple(light)),'MULTIPLY'); c=t.mix(t.math('MULTIPLY',t.ramp(t.math('ADD',t.math('FRACT',t.math('MULTIPLY',a,5.31)),t.math('MULTIPLY',t.math('SUBTRACT',n1,.5),.9)),[(.68,0),(.92,1)]),.75),c,(.085,.058,.026)); c=t.mix(1,c,t.ramp(n2,[(.28,.34),(.70,1.28)]),'MULTIPLY'); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':.97,'Specular IOR Level':.15,'Normal':t('Bump',{'Height':n2,'Strength':1.,'Distance':.006})})); return m
def printed(name,image,rough=.85,stain=.35,coat=0.,tint=(1.,1.,1.),spec=.3,wrinkle=.0004):
    """paper, a dial, a label: a drawn picture on it, with stains"""
    m,t=material(name); uv=t('UVMap',uv_map='UVMap').outputs[0]; P=t('NewGeometry').outputs['Position']; i=t('TexImage',{0:uv}); i.image=bpy.data.images.load(image,check_existing=True); i.image.colorspace_settings.name='sRGB'; n=noise(t,P,17.,6.,.62); c=t.mix(1,i.outputs[0],tuple(tint),'MULTIPLY'); c=t.mix(t.math('MULTIPLY',t.ramp(n,[(.44,0),(.68,1)]),stain),c,t.mix(1,c,(.55,.43,.28),'MULTIPLY')); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':rough,'Specular IOR Level':spec,'Coat Weight':coat,'Coat Roughness':.12,'Normal':t('Bump',{'Height':noise(t,P,60.,4.),'Strength':.6,'Distance':wrinkle})})); return m
def veil(name,image,col):
    """what turns too fast for the eye: the picture says how much of it is there, and that share of grains of a millimetre is solid. Unreal knows only solid or open for such a skin and smooths the grains over the pictures.
    The grains come from the picture coordinates by plain arithmetic: a noise would fade out with the distance, and the spokes with it"""
    m,t=material(name); uv=t('UVMap',uv_map='UVMap').outputs[0]; i=t('TexImage',{0:uv}); i.image=bpy.data.images.load(image,check_existing=True); i.image.colorspace_settings.name='Non-Color'; q=t('SeparateXYZ',{0:uv}); fr=lambda x:t.math('FRACT',x); mu=lambda x,y:t.math('MULTIPLY',x,y); ad=lambda x,y:t.math('ADD',x,y)
    cell=lambda x,n:(lambda y:t.math('SUBTRACT',y,fr(y)))(mu(x,n)); a,b=fr(mu(cell(q.outputs[0],170.),.1031)),fr(mu(cell(q.outputs[1],760.),.1031)); d=ad(ad(mu(a,ad(b,33.33)),mu(b,ad(a,33.33))),mu(a,ad(a,33.33))); h=fr(mu(ad(ad(a,d),ad(b,d)),ad(a,d)))
    k=t.math('LESS_THAN',h,t('SeparateColor',{0:i.outputs[0]}).outputs[0]); t.surf(t('MixShader',{0:k,1:t('BsdfTransparent'),2:t('BsdfDiffuse',{'Color':(*col,1)})})); return m
def webbed(name,image,col=(.165,.150,.125)):
    """old spider webs: a drawn picture with holes, grey with dust"""
    m,t=material(name); uv=t('UVMap',uv_map='UVMap').outputs[0]; i=t('TexImage',{0:uv}); i.image=bpy.data.images.load(image,check_existing=True); i.image.colorspace_settings.name='Non-Color'; k=t('SeparateColor',{0:i.outputs[0]}).outputs[0]; t.surf(t('MixShader',{0:k,1:t('BsdfTransparent'),2:t('BsdfDiffuse',{'Color':(*col,1)})})); return m
