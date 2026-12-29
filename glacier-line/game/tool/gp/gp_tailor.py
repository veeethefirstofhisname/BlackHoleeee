"""gp_tailor.py: clothes that are cut for one body, sewn, and hung on it by a cloth simulation. Used by gp.py; what a person wears stands in gp_cast.py.

How a piece comes to be: a part of the body surface (standing with the arms held out) is cut out with planes, widened to the measures of the garment (a belt around the trunk plus spare
cloth, tubes around arms and legs), moved into the rest pose, and there it falls: cloth keeps the lengths of the pattern, so what is too much becomes folds. After that come thickness,
hems, seams, collar, pockets, buttons. Every piece knows its threads (attribute `cloth`: metres across and along) and gets its own flat layout for pictures (uv layer `pack`).
Lengths in metres, x>0 is the left side of the person, -y is ahead (gp.py turns everything round at the end)."""
import sys; sys.path.insert(0,'/tmp/claude-0/s/952884577171/scratchpad/b3d/py')
from cast import *
import drape as dr,bmesh
from scipy.spatial import cKDTree,ConvexHull
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import spsolve
from scipy.ndimage import gaussian_filter,gaussian_filter1d,map_coordinates
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1)); un=lambda a:a/(np.linalg.norm(a,axis=-1,keepdims=True)+1e-12)
# how cloth behaves: bending stiffness, mass, stretch stiffness, thickness in mm
STUFF=dict(jersey=(.10,.18,13.,.9),linen=(.30,.20,24.,.6),poplin=(.22,.17,24.,.5),twill=(.55,.34,26.,1.0),denim=(1.1,.42,30.,1.2),canvas=(1.7,.42,32.,1.4),wool=(.7,.36,20.,1.6),knit=(.9,.42,13.,3.0),fleece=(1.2,.36,14.,3.2),corduroy=(.9,.42,26.,1.6),suiting=(1.2,.40,26.,1.5))
class Axis:
    """a limb as a soft line; places on it: metres from the first joint, angle around it, distance from it"""
    def __init__(s,J,ref,back=.16,ahead=.34):
        P=np.array(J,float); P=np.concatenate([[P[0]-un(P[1]-P[0])*back],P,[P[-1]+un(P[-1]-P[-2])*ahead]])
        for _ in range(4): P=np.concatenate([P[:1],np.stack([P[:-1]*.75+P[1:]*.25,P[:-1]*.25+P[1:]*.75],1).reshape(-1,3),P[-1:]])
        l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; k=np.linspace(0,l[-1],500); s.P=np.stack([np.interp(k,l,P[:,i]) for i in range(3)],1); s.T=un(np.gradient(s.P,axis=0)); s.l=k-cKDTree(s.P).query(np.array(J[0]))[1]*k[1]; v=np.array(ref,float); s.a=np.empty_like(s.P)
        for i in range(500): v=un(v-s.T[i]*(v@s.T[i])); s.a[i]=v
        s.b=np.cross(s.T,s.a); s.tree=cKDTree(s.P)
    def side(s,to):
        if (s.b[250]@np.array(to))<0: s.b=-s.b
        return s
    def at(s,X): j=s.tree.query(X)[1]; t=((X-s.P[j])*s.T[j]).sum(1); q=X-s.P[j]-s.T[j]*t[:,None]; return s.l[j]+t,np.arctan2((q*s.b[j]).sum(1),(q*s.a[j]).sum(1)),np.linalg.norm(q,axis=1)
    def put(s,S,ph,r): f=lambda A:np.stack([np.interp(S,s.l,A[:,i]) for i in range(3)],1); ex=(np.maximum(S-s.l[-1],0)+np.minimum(S-s.l[0],0))[:,None]; return f(s.P)+f(s.T)*ex+(un(f(s.a))*np.cos(ph)[:,None]+un(f(s.b))*np.sin(ph)[:,None])*r[:,None]
class Form:
    """the body the clothes are cut for. A: its points with the arms held out, P: the same in the rest pose, F: faces, W: weights, T: 4x4 of every bone from A to P, J: joints in A by the names of MPFB"""
    def __init__(s,A,P,F,W,names,T,J):
        s.A,s.P,s.F,s.W,s.names,s.T,s.J=A,P,[tuple(f) for f in F],W,names,T,{k:np.array(v) for k,v in J.items()}; s.tree=cKDTree(A); has=lambda q,x='':[i for i,n in enumerate(names) if n.startswith(q) and n.endswith(x)]; ARM_=('upperarm','lowerarm','wrist','metacarpal','finger'); s.wa=W[:,has(ARM_)].sum(1); s.wl=W[:,has(('upperleg','lowerleg','foot','toe'))].sum(1); s.wh=W[:,has(('neck03','head'))].sum(1)
        s.ax={x:Axis([s.J['upperarm01.'+x],s.J['lowerarm01.'+x],s.J['wrist.'+x]],(0,0,1)).side((0,-1,0)) for x in 'LR'}; s.lx={x:Axis([s.J['upperleg01.'+x],s.J['lowerleg01.'+x],s.J['foot.'+x]],(0,-1,0)).side((1 if x=='L' else -1,0,0)) for x in 'LR'}
        s.zs=s.J['upperarm01.L'][2]; s.xs=abs(s.J['upperarm01.L'][0]); s.zh=s.J['upperleg01.L'][2]; s.arm=np.linalg.norm(s.J['upperarm01.L']-s.J['lowerarm01.L']); s.fore=np.linalg.norm(s.J['wrist.L']-s.J['lowerarm01.L']); s.thigh=np.linalg.norm(s.J['upperleg01.L']-s.J['lowerleg01.L']); s.shin=np.linalg.norm(s.J['foot.L']-s.J['lowerleg01.L'])
        mid=(np.abs(A[:,0])<.012)&(s.wa<.1)&(A[:,2]<s.zh+.05)&(A[:,2]>s.zh-.25); s.zc=A[mid][:,2].min()                         # the crotch
        k=s.wa<.30; s.zg=np.arange(s.zc-.06,s.zs+.03,.008); s.th=np.linspace(-np.pi,np.pi,181); R=[];Y=[]; c=np.stack([np.sin(s.th),-np.cos(s.th)],1); B_=A[k]
        for z in s.zg: b=B_[np.abs(B_[:,2]-z)<.013]; Y.append((b[:,1].min()+b[:,1].max())/2)
        s.yc=gaussian_filter1d(np.array(Y),6.)
        for z,y in zip(s.zg,s.yc): b=B_[np.abs(B_[:,2]-z)<.013][:,:2]-[0,y]; q=ConvexHull(b).equations; d=c@q[:,:2].T; R.append(np.where(d>1e-6,-q[:,2]/np.where(d>1e-6,d,1),9.).min(1))
        s.Rh=gaussian_filter(np.array(R),(1.4,1.6),mode=('nearest','wrap')); s.Ch=(np.hypot(s.Rh,np.gradient(s.Rh,s.th,axis=1))[:,:-1]*(s.th[1]-s.th[0])).sum(1)
        s.chest=float(s.Ch[(s.zg>s.zs-.24)&(s.zg<s.zs-.08)].max()); w=(s.zg>s.zh+.06)&(s.zg<s.zs-.22); s.zw=float(s.zg[w][s.Ch[w].argmin()]); s.waist=float(s.Ch[w].min()); h=(s.zg>s.zc)&(s.zg<s.zw); s.hips=float(s.Ch[h].max()); print(f'   measures: chest {s.chest:.2f} waist {s.waist:.2f} at {s.zw:.2f} hips {s.hips:.2f}, crotch at {s.zc:.2f}, shoulder {s.zs:.2f}, hip joint {s.zh:.2f}')
    def belt(s,th,z): return map_coordinates(s.Rh,[(z-s.zg[0])/.008,(th+np.pi)/(s.th[1]-s.th[0])],order=1,mode='nearest')
    def round_(s,z): return np.interp(z,s.zg,s.Ch)
    def mid(s,z): return np.interp(z,s.zg,s.yc)
    def polar(s,X): y=s.mid(X[:,2]); return np.arctan2(X[:,0],-(X[:,1]-y)),np.hypot(X[:,0],X[:,1]-y)
    def pose(s,X,W): Q=np.einsum('nb,bij->nij',W,s.T); return (Q[:,:3,:3]@X[...,None])[...,0]+Q[:,:3,3]
def chest(F,X):
    """1 in front between the shoulders and the waist, 0 elsewhere, soft in between: here cloth lies calm"""
    h=F.zs-F.zw; z=X[:,2]; return ss(F.zs-.06*h,F.zs-.20*h,z)*ss(F.zw+.05*h,F.zw+.22*h,z)*ss(.015,-.02,X[:,1]-F.mid(np.clip(z,F.zc,F.zs)))*ss(F.xs*1.02,F.xs*.84,np.abs(X[:,0]))
def calm(s):
    """the net of the body is very dense at two places of the chest; the cloth must not take that over, or it crumples there: around them the points are laid out evenly, as far apart as their neighbours, and flat"""
    bm=s.bm; bm.verts.index_update(); bm.verts.ensure_lookup_table(); V=np.array([v.co for v in bm.verts]); E=np.array([[e.verts[0].index,e.verts[1].index] for e in bm.edges]); w=chest(s.form,V); rim=np.array([v.is_boundary for v in bm.verts])
    if not (w>.3).any(): return
    n=len(V); l=np.linalg.norm(V[E[:,0]]-V[E[:,1]],axis=1); d=np.maximum(np.bincount(E.ravel(),minlength=n),1); m=(np.bincount(E[:,0],l,n)+np.bincount(E[:,1],l,n))/d; k=(w>.2)&(m<.62*np.median(m[w>.2]))
    if k.sum()<6: return
    k&=cKDTree(V[k]).query_ball_point(V,.012,return_length=True)>5
    if not k.any(): return
    r=cKDTree(V[k]).query(V)[0]; free=(r<.042)&~rim&(w>.02); i=np.nonzero(free)[0]; re=np.full(n,-1); re[i]=np.arange(len(i)); A=coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)).tocsr(); L=diags(d.astype(float)).tocsr()-A; X=V.copy(); X[i]=np.stack([spsolve(L[i][:,i].tocsc(),np.asarray(A[i][:,~free]@V[~free][:,q]).ravel()) for q in range(3)],1)
    for v,x in zip(bm.verts,X): v.co=Vector(x)
    print(f'   the net of the chest laid out evenly: {len(i)} points around {int(k.sum())} dense ones, moved by at most {np.linalg.norm(X-V,axis=1).max()*1000:.0f} mm',flush=True)
def dome(F):
    """the trunk as a tailor's dummy: every height a plain oval that holds the body, and from the waist to the shoulders one single soft curve without any relief of the chest"""
    R0=F.Rh; zg=F.zg; th=F.th; sn,cs=np.sin(th),np.cos(th); R=R0.copy(); inn=np.nonzero((zg>F.zc+.04)&(zg<F.zs+.02))[0]; n=2.35
    for i in inn: x,y=R0[i]*sn,R0[i]*cs; a=np.abs(x).max(); b=np.where(cs>0,y.max(),-y.min())*1.015; g_=float(ss(F.zc+.06,F.zc+.17,zg[i])); R[i]=np.maximum(R0[i]-.002*g_,R0[i]+g_*((np.abs(sn/a)**n+np.abs(cs/b)**n)**(-1/n)-R0[i]))
    i0,i1=np.searchsorted(zg,F.zw),np.searchsorted(zg,F.zs-.035); k=np.arange(i0,i1+1); S=gaussian_filter(R,(2.,2.),mode=('nearest','wrap'))
    for j in range(R.shape[1]):
        v=S[k,j]; h=[0]                                                                   # upper hull along the height: what hangs from the widest place hangs straight
        for q in range(1,len(k)):
            while len(h)>1 and (v[h[-1]]-v[h[-2]])*(q-h[-2])<=(v[q]-v[h[-2]])*(h[-1]-h[-2]): h.pop()
            h.append(q)
        S[k,j]=np.interp(np.arange(len(k)),h,v[h])
    return np.maximum(gaussian_filter(S,(2.5,2.5),mode=('nearest','wrap')),R0-.0012)
def dummy(F,wa,E):
    """the stand on which clothes hang: the trunk as cloth spans it, from the farthest places around, without any detail of the body below"""
    A=F.A; z=A[:,2]; th,r=F.polar(A); keep=F.Rh; F.Rh=dome(F); R=F.belt(th,z); F.Rh=keep; w=ss(.30,.06,F.wa)*ss(F.zc+.03,F.zc+.15,z)*ss(F.zs+.005,F.zs-.06,z)*(F.wh<.2); y=F.mid(z); X=A.copy(); q=np.maximum(R-r,0)*w; X[:,0]+=np.sin(th)*q; X[:,1]-=np.cos(th)*q; E=np.array(E); M=coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(len(A),)*2).tocsr(); d=np.maximum(np.bincount(E.ravel(),minlength=len(A)),1)[:,None]; w2=(w*.55)[:,None]
    for _ in range(24): X+=w2*((M@X)/d-X)
    # the net is ten times as dense at two places of the chest: rounds from point to point leave them as small bumps under every shirt. So in front the distance from the middle is evened out by area, over 25 mm
    c=chest(F,A)*ss(.35,.08,F.wa)*(F.wh<.2); i=np.nonzero(c>.004)[0]; t3=np.array([(f[0],f[j],f[j+1]) for f in F.F for j in range(1,len(f)-1)]); a3=.5*np.linalg.norm(np.cross(X[t3[:,1]]-X[t3[:,0]],X[t3[:,2]]-X[t3[:,0]]),axis=1); ar=np.zeros(len(X)); [np.add.at(ar,t3[:,j],a3/3) for j in range(3)]
    r=np.hypot(X[:,0],X[:,1]-y); u=un(np.stack([X[:,0],X[:,1]-y],1)); ok=np.nonzero((F.wa<.45)&(F.wh<.2)&(X[:,1]<y+.03))[0]; T_=cKDTree(X[ok]); new=r.copy()
    for n_,q in zip(i,T_.query_ball_point(X[i],.070)): q=ok[q]; g=ar[q]*np.exp(-((X[q]-X[n_])**2).sum(1)/(2*.025**2)); new[n_]=r[n_]+c[n_]*((g*r[q]).sum()/max(g.sum(),1e-12)-r[n_])
    print(f'   the chest of the dress form evened out: {len(i)} points, at most {np.abs(new-r).max()*1000:.1f} mm',flush=True); X[:,0]+=u[:,0]*(new-r); X[:,1]+=u[:,1]*(new-r)
    D=X-A; Q=np.einsum('nb,bij->nij',F.W,F.T); return X,F.P+(Q[:,:3,:3]@D[...,None])[...,0]
def near(tree,X,W,k=6):
    d,j=tree.query(X,k=k); g=1/np.maximum(d,.002)**2; g/=g.sum(1,keepdims=True); return (W[j]*g.reshape(*g.shape,*[1]*(W.ndim-1))).sum(1)
def loose(bm):
    """a cut can leave a snippet of a few points beside the piece: it goes away"""
    seen=set(); G=[]
    for v in bm.verts:
        if v in seen: continue
        g=[v]; seen.add(v)
        for q in g:
            for e in q.link_edges:
                w=e.other_vert(q)
                if w not in seen: seen.add(w); g.append(w)
        G.append(g)
    big=max(len(g) for g in G); off=[v for g in G if len(g)<max(12,big*.01) for v in g]
    if off: print(f'   {len(off)} points in snippets taken away'); bmesh.ops.delete(bm,geom=off,context='VERTS')
def short_(bm,least=.0022):
    """very short edges go away, one at a time in every neighbourhood: a whole field of them collapsed at once would shrink to a single point (it did, at every wrist)"""
    for r in range(8):
        used=set(); q=[]
        for e in sorted((e for e in bm.edges if e.calc_length()<least and not(e.verts[0].is_boundary and e.verts[1].is_boundary)),key=lambda e:e.calc_length()):
            a,b=e.verts
            if a in used or b in used: continue
            q.append(e); [used.update(x.verts) for v in(a,b) for x in v.link_edges]
        if not q: break
        for e in q:                                                                              # the outline stays exact: the point inside goes to the one on the edge
            a,b=e.verts
            if a.is_boundary: b.co=a.co.copy()
            elif b.is_boundary: a.co=b.co.copy()
        bmesh.ops.collapse(bm,edges=q)
class Piece:
    """a garment while it is made: V points on the stand, F faces, a: numbers per point"""
    def __init__(s,form,keep,level): 
        f=[q for q in form.F if all(keep[i] for i in q)]; u=np.unique(np.concatenate([list(q) for q in f])); re=np.full(len(keep),-1); re[u]=np.arange(len(u)); me=bpy.data.meshes.new('piece'); me.from_pydata(form.A[u].tolist(),[],[[int(re[i]) for i in q] for q in f]); o=bpy.data.objects.new('piece',me); bpy.context.scene.collection.objects.link(o); m=dr.finer(o,level); bpy.data.objects.remove(o,do_unlink=True); bpy.data.meshes.remove(me); s.bm=bmesh.new(); s.bm.from_mesh(m); bpy.data.meshes.remove(m); s.form=form; s.a={}
    def cut(s,co,no,where=None):
        """takes away what lies beyond a plane; where(points)->bool: only there"""
        bm=s.bm; bm.faces.ensure_lookup_table(); fs=list(bm.faces)
        if where is not None: k=where(np.array([f.calc_center_median() for f in fs])); fs=[f for f,q in zip(fs,k) if q]
        g=set(fs); [g.update(f.edges) for f in fs]; [g.update(f.verts) for f in fs]; bmesh.ops.bisect_plane(bm,geom=list(g),dist=1e-5,plane_co=co,plane_no=no,clear_outer=True)
    def carve(s,f):
        """takes away everything where f(points) is above 0, along the exact line f=0"""
        bm=s.bm; la=bm.verts.layers.float_vector.new('home'); v=list(bm.verts); X=np.array([q.co for q in v]); h=f(X)
        for q,x,y in zip(v,X,h): q[la]=Vector(x); q.co=Vector((x[0],x[1],y*10))
        fs=[p for p in bm.faces if max(q.co.z for q in p.verts)>-1e-6]; g=set(fs); [g.update(p.edges) for p in fs]; [g.update(p.verts) for p in fs]; bmesh.ops.bisect_plane(bm,geom=list(g),dist=1e-6,plane_co=(0,0,0),plane_no=(0,0,1),clear_outer=True)
        for q in bm.verts: q.co=q[la].copy()
        bm.verts.layers.float_vector.remove(bm.verts.layers.float_vector['home'])
    def slit(s,co,no,where):
        """opens the cloth along a plane without taking anything away"""
        bm=s.bm; fs=[f for f in bm.faces if where(np.array([f.calc_center_median()]))[0]]; g=set(fs); [g.update(f.edges) for f in fs]; [g.update(f.verts) for f in fs]; r=bmesh.ops.bisect_plane(bm,geom=list(g),dist=1e-5,plane_co=co,plane_no=no); n=np.array(no,float); c=np.array(co,float); on=lambda v:abs((np.array(v.co)-c)@n)<2e-5
        for q in bm.verts:
            if on(q): q.co=Vector(np.array(q.co)-n*((np.array(q.co)-c)@n))
        for _ in range(8):                                                                      # short edges at the line are melted into the line before it is opened: so both edges have the same points
            used=set(); m=[]
            for q in sorted((q for q in bm.edges if (on(q.verts[0]) or on(q.verts[1])) and q.calc_length()<.0026 and len(q.link_faces)==2 and where(np.array([(np.array(q.verts[0].co)+np.array(q.verts[1].co))/2]))[0]),key=lambda q:q.calc_length()):
                a,b=q.verts
                if a in used or b in used: continue
                if on(a) and not on(b): b.co=a.co.copy()
                elif on(b) and not on(a): a.co=b.co.copy()
                m.append(q); [used.update(x.verts) for v in(a,b) for x in v.link_edges]
            if not m: break
            bmesh.ops.collapse(bm,edges=m)
        e=[q for q in bm.edges if len(q.link_faces)==2 and all(abs((np.array(v.co)-c)@n)<2e-5 for v in q.verts) and where(np.array([(np.array(q.verts[0].co)+np.array(q.verts[1].co))/2]))[0]]; bmesh.ops.split_edges(bm,edges=e)
    def line(s,f,where):
        """edges along the exact line f=0, nothing is taken away: a seam where the threads change their direction"""
        bm=s.bm; la=bm.verts.layers.float_vector.new('home'); v=list(bm.verts); X=np.array([q.co for q in v]); h=f(X); bm.verts.index_update()
        fs=[p for p in bm.faces if min(h[q.index] for q in p.verts)<0<max(h[q.index] for q in p.verts)]; k=where(np.array([p.calc_center_median() for p in fs])) if fs else []; fs=[p for p,q in zip(fs,k) if q]
        for q,x,y in zip(v,X,h): q[la]=Vector(x); q.co=Vector((x[0],x[1],y*10))
        g=set(fs); [g.update(p.edges) for p in fs]; [g.update(p.verts) for p in fs]; bmesh.ops.bisect_plane(bm,geom=list(g),dist=.012,plane_co=(0,0,0),plane_no=(0,0,1))
        for q in bm.verts: q.co=q[la].copy()
        bm.verts.layers.float_vector.remove(bm.verts.layers.float_vector['home'])
    def done(s):
        """back to arrays; thin slivers along the cuts are melted"""
        bm=s.bm; bmesh.ops.remove_doubles(bm,verts=[v for v in bm.verts if v.is_boundary and False],dist=1e-5); short_(bm); calm(s);  bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS'); loose(bm); bm.normal_update(); bm.verts.index_update(); s.V=np.array([v.co for v in bm.verts]); s.N=np.array([v.normal for v in bm.verts]); s.F=[[v.index for v in f.verts] for f in bm.faces]; s.E=np.array([[v.index for v in e.verts] for e in bm.edges]); s.BE=np.array([[v.index for v in e.verts] for e in bm.edges if len(e.link_faces)==1]); bm.free(); s.bm=None; s.n=len(s.V); f=s.form
        lab=dr.connected_components(coo_matrix((np.ones(len(s.E)),(s.E[:,0],s.E[:,1])),shape=(s.n,)*2),directed=False)[1]; assert lab.max()==0,('the piece falls apart',np.bincount(lab)); s.W=near(f.tree,s.V,f.W); s.wa=near(f.tree,s.V,f.wa); s.wl=near(f.tree,s.V,f.wl); s.deg=np.maximum(np.bincount(s.E.ravel(),minlength=s.n),1); s.M=coo_matrix((np.ones(len(s.E)*2),(np.r_[s.E[:,0],s.E[:,1]],np.r_[s.E[:,1],s.E[:,0]])),shape=(s.n,)*2).tocsr(); s.b=np.zeros(s.n,bool); s.b[s.BE.ravel()]=True; return s
    def even(s,X,rounds,w=1.,fix=None):
        w=np.broadcast_to(np.asarray(w,float).reshape(-1,1) if np.ndim(w) else w,(s.n,1)); w=np.where(fix[:,None],0,w) if fix is not None else w; X=np.array(X,float); one=X.ndim==1; X=X[:,None] if one else X
        for _ in range(rounds): X=X+w*((s.M@X)/s.deg[:,None]-X)
        return X[:,0] if one else X
    def loops(s):
        """the open edges, each as a closed row of points"""
        nb={}; [(nb.setdefault(int(a),[]).append(int(b)),nb.setdefault(int(b),[]).append(int(a))) for a,b in s.BE]; seen=set(); L=[]
        for q in nb:
            if q in seen: continue
            p=[q]; seen.add(q)
            while True:
                r=[x for x in nb[p[-1]] if x not in seen]
                if not r: break
                p.append(r[0]); seen.add(r[0])
            L.append(np.array(p))
        return sorted(L,key=lambda q:-len(q))
def waves(X,amp,seed=5):
    """soft unevenness, from which folds can start"""
    g=np.random.default_rng(seed); r=np.zeros(len(X))
    for l,a in((.16,1.),(.09,.7),(.055,.45)):
        for _ in range(5): k=un(g.normal(0,1,3))*[1.,1.,.55]; r+=a*np.sin(X@k*2*np.pi/l+g.uniform(0,6.28))
    return amp*r/3.
def corners(p):
    """the open edges as rows of points; corners stay where they are"""
    R=p.R0; out=[]
    for l in p.loops(): a,b=np.roll(l,1),np.roll(l,-1); c=(un(R[l]-R[a])*un(R[b]-R[l])).sum(1)<.72; out.append((l,a,b,c))
    return out
def along(X,L,rounds):
    """open edges become calm lines"""
    X=X.copy()
    for _ in range(rounds):
        for l,a,b,c in L: q=.5*X[l]+.25*(X[a]+X[b]); X[l]=np.where(c[:,None],X[l],q)
    return X
def carry(p,q):
    """the shape of the coarse piece q for the points of the finer piece p"""
    T=[(f[0],f[j],f[j+1]) for f in q.F for j in range(1,len(f)-1)]; tr=BVHTree.FromPolygons(q.R0.tolist(),T); T=np.array(T); X=p.R0.copy(); X[:,0]+=np.where(np.abs(p.V[:,0]-p.k.get('slit',0.))<.012,np.where(p.right,-.0007,.0007),0) if hasattr(p,'right') else np.sign(p.V[:,0])*.0007; I=np.array([tr.find_nearest(Vector(x))[2] for x in X]); a,b,c=[q.R0[T[I,i]] for i in range(3)]; e,f,g=b-a,c-a,p.R0-a; ee,ff,ef,ge,gf=[(x*y).sum(1) for x,y in((e,e),(f,f),(e,f),(g,e),(g,f))]; D=np.maximum(ee*ff-ef**2,1e-14); v=np.clip((ff*ge-ef*gf)/D,-.3,1.3); w=np.clip((ee*gf-ef*ge)/D,-.3,1.3); A,B1,C1=[q.X[T[I,i]] for i in range(3)]; return p.even(A*(1-v-w)[:,None]+B1*v[:,None]+C1*w[:,None],2,.35,p.b)
def push(v,tree,off,reach=.03):
    """points below a layer go above it; what lies beside its edge is left alone"""
    v=np.array(v)
    for i,p in enumerate(v):
        l,n,_,d=tree.find_nearest(Vector(p),reach)
        if l is None: continue
        w=Vector(p)-l; q=w.dot(n)
        if q<off and (w-n*q).length<.0025: v[i]=p+np.array(n)*(off-q)
    return v
def settle(p,V,layers,rounds=4,bend=.0045):
    """the cloth stays outside of every layer below it, without spikes"""
    for r in range(rounds):
        W=V
        for tree,off in layers: W=push(W,tree,off)
        near=np.linalg.norm(W-V,axis=1)>.0004; V=W
        if r==rounds-1 or not near.any(): break
        w=near.astype(float)
        for _ in range(3): w=np.maximum(w,(p.M@w>0)*1.)
        for _ in range(2): V=V+(w*.5)[:,None]*((p.M@V)/p.deg[:,None]-V)
    for _ in range(8):
        d=(p.M@V)/p.deg[:,None]-V; bad=(np.linalg.norm(d,axis=1)>bend)&~p.b
        if not bad.any(): break
        V=V+(bad*.5)[:,None]*d
    return V
def despike(p,V,R):
    """cloth that was torn into a point by the simulation (edges much longer than their pattern) is laid flat again; the open ends stay as they are, else the rings of sleeves and legs would shrink"""
    l0=np.linalg.norm(R[p.E[:,0]]-R[p.E[:,1]],axis=1); V=V.copy(); all_=0; me=float(np.median(l0)); lap=lambda X:(p.M@X)/p.deg[:,None]-X
    for r in range(8):
        l=np.linalg.norm(V[p.E[:,0]]-V[p.E[:,1]],axis=1); b=l>np.maximum(l0*1.9,me*1.6); d=lap(V); k=np.linalg.norm(d,axis=1)>max(.85*me,.004); w=np.zeros(p.n); w[p.E[b].ravel()]=1; w=np.maximum(w,k); w[p.b]=0
        if w.sum()<1: break
        for _ in range(2): w=np.maximum(w,(p.M@w>0)*.7*(w==0))
        w[p.b]=0; all_=max(all_,int((w>0).sum())); w=w[:,None]
        for _ in range(5): V=V+w*.5*lap(V); V=V-w*.46*lap(V)
        V=V+w*.35*lap(V)
    if all_: print(f'   pointed cloth laid flat: {all_} points, rounds {r+1}')
    return V
def shot_away(p,P,V,R,far):
    """single points that shot away in the simulation (caught between two layers) are laid back like the cloth around them"""
    D=V-P; a,b=p.E[:,0],p.E[:,1]; l=np.linalg.norm(V[a]-V[b],axis=1); r=np.maximum(np.linalg.norm(R[a]-R[b],axis=1),np.linalg.norm(P[a]-P[b],axis=1)); bad=~np.isfinite(D).all(1)|(np.linalg.norm(D,axis=1)>far); q=l>2.5*r+.006; bad[a[q]]=True; bad[b[q]]=True
    if not bad.any(): return V
    for _ in range(5): bad=bad|(np.asarray(p.M@bad.astype(float)).ravel()>0)
    if bad.mean()>.35: print('   simulation not usable, plain fall',flush=True); return P
    D[bad]=0; print('   laid back',int(bad.sum()),'points of',p.n,flush=True); return P+spread(p,D,~bad,300)
def cloth_sim(p,P,R,pins,layers,form_o,cols,stuff,frames=45,ties=(),quality=7,off=.003,start=None):
    if start is None: N_=normals(P,p.F); P=P+N_*(np.abs(waves(P,.0045))*np.clip(1-pins,0,1)*~p.b)[:,None]
    else: P=carry(p,start); frames=p.k.get('fine',14); quality=6
    """the piece falls into place. P: start, R: lengths it keeps, pins: weight per point"""
    b_,m_,t_,th=STUFF[stuff]; t0=time.time(); k=np.nonzero(pins>.001)[0]; L_=corners(p); P=settle(p,P,[(t_,off) for t_,_ in layers],2); V=dr.simulate(P,p.F,R,(k,pins[k]),[form_o]+cols,(1.,b_,m_,t_),frames=frames,quality=quality,ties=[(int(a),int(b)) for a,b in ties]); d=np.linalg.norm(V-P,axis=1); ok=np.isfinite(V).all() and np.percentile(d,99)<.16; print(f'   hung {p.n} points in {time.time()-t0:.0f} s, moved {np.median(d)*1000:.0f} mm, 99 % {np.percentile(d,99)*1000:.0f}, most {d.max()*1000:.0f} mm {"" if ok else "NOT USED"}',flush=True); V=V if ok else P; V=shot_away(p,P,V,R,.10 if start is not None else .30)
    V=despike(p,V,R); e=np.linalg.norm(p.V[p.E[:,0]]-p.V[p.E[:,1]],axis=1).mean(); V=settle(p,V,layers,4,.0045*e/.0125); V=along(V,L_,4); return settle(p,V,layers,2,.0045*e/.0125)
wrap=lambda a:(np.asarray(a)+np.pi)%(2*np.pi)-np.pi
def tailored(p,P,share,w,layers,rounds=140,crease=None):
    """a sleeve or a leg that was cut by a tailor: the simulated piece keeps how it hangs, but loses the nest of small folds. P: the plain tube around the limb, share: how much of the small folds goes, w: where; crease: metres outwards per point (a pressed crease)"""
    D=p.X-P; G=D.copy(); e=np.linalg.norm(p.V[p.E[:,0]]-p.V[p.E[:,1]],axis=1).mean(); n=int(rounds*min(1.,(.006/e))**2)+6
    for _ in range(n): G=.4*G+.6*(p.M@G)/p.deg[:,None]
    X=P+G+(1-share)*(D-G); X=X if crease is None else X+normals(X,p.F)*crease[:,None]; p.X=p.X*(1-w)[:,None]+X*w[:,None]; p.X=settle(p,p.X,layers,3,.0045*e/.0125)
def no_crumples(p,stuff,layers,rounds=7):
    """cloth can not fold sharper than its thickness allows: where neighbouring points look into too different directions the fold is opened until it is a soft one. The cut edges stay as they are"""
    r=.0025+.003*STUFF[stuff][3]; e=np.linalg.norm(p.X[p.E[:,0]]-p.X[p.E[:,1]],axis=1).mean(); a_=(1-math.cos(min(e/r,1.35)))/2; free=~p.b; n_=0; X=p.X.copy()
    for _ in range(rounds):
        N=normals(X,p.F); a=1-(N*((p.M@N)/p.deg[:,None])).sum(1); w=ss(.55*a_,1.25*a_,a)*free; n_=max(n_,int((w>.5).sum()))
        for _ in range(2): w=np.maximum(w,.8*(p.M@w)/p.deg)*free
        for _ in range(9): X=X+(.6*w)[:,None]*((p.M@X)/p.deg[:,None]-X)
    d=np.linalg.norm(X-p.X,axis=1); p.X=settle(p,X,layers,3,.0045*e/.0125); print(f'   sharp folds opened: {n_} points, moved by at most {d.max()*1000:.0f} mm (threads {e*1000:.1f} mm apart, smallest radius {r*1000:.1f} mm)',flush=True)
def lifted(p,X,layers,rounds=9,soft=16):
    """outside of every layer below, lifted in wide soft hills and not point by point"""
    for r in range(rounds):
        W=X
        for tree,off in layers: W=push(W,tree,off+.0005)
        D=W-X; h=np.linalg.norm(D,axis=1); q=h>.0004
        if not q.any(): break
        for _ in range(soft): D=D+.5*((p.M@D)/p.deg[:,None]-D)
        g=np.linalg.norm(D,axis=1); X=X+D*min(3.,max(1.,float(np.percentile(h[q]/np.maximum(g[q],1e-6),60))))
    return X
def padded(p,w,thick,layers,length=.024):
    """padding and stiff lining: where w is 1 the cloth stands `thick` farther out and has no waves shorter than about twice `length`; the cut edges and the neckline stay"""
    e=np.linalg.norm(p.X[p.E[:,0]]-p.X[p.E[:,1]],axis=1).mean(); w=w*~p.b*ss(.010,.040,p.neck); X=p.X+normals(p.X,p.F)*(np.asarray(thick)*w)[:,None]
    for _ in range(int((length/e)**2*4)+2): X=X+(.5*w)[:,None]*((p.M@X)/p.deg[:,None]-X)
    p.X=settle(p,lifted(p,X,layers),layers,3,.0045*e/.0125)
def spread(p,D,known,rounds=160):
    """fills in what lies between the places where the measure is known"""
    D=D.copy()
    for _ in range(rounds): D=np.where(known[:,None],D,(p.M@D)/p.deg[:,None])
    return D
def limb_width(p,s_,r,k,L):
    """mean distance of the skin from the axis of the limb, along it"""
    g=np.linspace(-.02,L,40); m=np.array([np.median(r[k&(np.abs(s_-q)<.022)]) if (k&(np.abs(s_-q)<.022)).sum()>5 else np.nan for q in g]); ok=~np.isnan(m); return lambda q:np.interp(q,g[ok],gaussian_filter1d(m[ok],1.2))
UPPER=dict(neck=(.022,.088),wide=.014,start=None,fine=14,sleeve=.62,hem=-.02,ease=(.10,.10,.09),arm=(.075,.085,.09),fitted=0.,over=.0035,longer=(.012,.0),stuff='jersey',opening=None,slit=0.,buttons=None,frames=45,low=.0,level=1,cuff=0.,cuffease=.045,vee=0.,seams='set',drop=.004,tailor=0.,lay=.80,calm=.60,hang=0.,taper=.25,away=0.,last=None,corner=0.,nape=None,side=.008,pad=None)
def hangs(F,layers,least,hem,taper):
    """how far the trunk of a jacket stands off from its middle: outside of everything below it (pockets, belt, shirt), and from the widest place down it hangs straight, narrower by at most `taper` per metre above the hips. Gives r(angle, height)"""
    zg=np.arange(hem-.03,F.zs-.14,.009); th=np.linspace(-np.pi,np.pi,121); Z,TH=np.meshgrid(zg,th,indexing='ij'); R=F.belt(TH.ravel(),Z.ravel()).reshape(Z.shape); B=R.copy()
    for i,z in enumerate(zg):
        o=Vector((0,float(F.mid(z)),z))
        for j,t in enumerate(th[:-1]):
            d=Vector((math.sin(t),-math.cos(t),0)); far=R[i,j]+(.055 if z<F.zs-.23 else .030)
            for tr,_ in layers[1:]:
                r=max(R[i,j]-.03,0.)
                for _q in range(7):
                    l,_n,_i,q=tr.ray_cast(o+d*r,d,far-r)
                    if l is None: break
                    r+=q+.0008; B[i,j]=max(B[i,j],r)
    B[:,-1]=B[:,0]; from scipy.ndimage import maximum_filter; B=gaussian_filter(maximum_filter(B,(3,5),mode=('nearest','wrap')),(1.6,2.2),mode=('nearest','wrap'))+least
    for i in range(len(zg)-2,-1,-1): B[i]=np.maximum(B[i],B[i+1]-(taper if zg[i]>F.zw-.02 else .02)*(zg[i+1]-zg[i]))
    B=gaussian_filter(B,(2.5,2.),mode=('nearest','wrap')); H=B.copy(); n=len(zg); i=np.arange(n)          # stretched like a skin over what stands out most: no ledge over the belt, no hollow at the small of the back
    for a in range(n):
        for b in range(a+2,n): w=((i[a+1:b]-a)/(b-a))[:,None]; H[a+1:b]=np.maximum(H[a+1:b],B[a]*(1-w)+B[b]*w)
    B=np.maximum(B,H-.0025); return lambda t,z:np.where(z<zg[-1],map_coordinates(B,[(z-zg[0])/.009,(t+np.pi)/(th[1]-th[0])],order=1,mode='nearest'),0.)
only=lambda w,d:np.where(w,d,30.*np.where(d<0,-1.,1.))          # distance d from a seam where w holds, far away elsewhere; keeps its sign, else a false seam runs along the border of w
def smin(a,b,r):
    """the smaller of two fields, with a round corner of about the radius r where they meet"""
    return np.minimum(a,b)-np.maximum(r-np.abs(a-b),0)**2/(4*r)
def upper(F,body_o,under,layers,**kw):
    """T-shirt, shirt, jacket, cardigan. neck: height of the neckline in front and behind above the shoulder joint; sleeve: 1 = to the elbow, 2 = to the wrist; hem: height above the crotch; ease: spare cloth around chest, waist, hem;
    arm: spare cloth around the arm at the top, the elbow and the end; fitted: 0 straight, 1 follows the waist; longer: cloth too long in the sleeves and in the trunk; opening: None or how far the open fronts stand apart (collar, waist, hem);
    buttons: height of the topmost closed button below the neckline (a shirt); cuff: length of a cuff; drop: armhole seam outside of the shoulder joint"""
    k={**UPPER,**kw}; A=F.A; z=A[:,2]; side=np.where(A[:,0]>0,1,0); s_=np.where(side==1,F.ax['L'].at(A)[0],F.ax['R'].at(A)[0]); end=F.arm*min(k['sleeve'],1)+F.fore*max(k['sleeve']-1,0); hem=F.zc+k['hem']; zcut=max(hem,F.zc+.045); arm=F.wa>.5
    if k['nape'] is not None: k['neck']=(k['neck'][0],float(F.J['neck01'][2]-F.zs+k['nape']))          # behind: measured from the lowest joint of the neck, the same place on every body
    nz=F.J['neck02'][2]; nk_=np.abs(A[np.abs(z-nz)<.012][:,0]); xn=float(np.percentile(nk_[nk_<.12],98))+k['wide']
    front=A[(np.abs(A[:,0])<.012)&(A[:,1]<0)&(np.abs(z-(F.zs+k['neck'][0]))<.02)][:,1].min(); rear=A[(np.abs(A[:,0])<.012)&(A[:,1]>0)&(np.abs(z-(F.zs+k['neck'][1]))<.02)][:,1].max(); a_,b_=np.array([0,front,F.zs+k['neck'][0]]),np.array([0,rear,F.zs+k['neck'][1]]); nn=un(np.array([0,-(b_-a_)[2],(b_-a_)[1]]))
    top_=A[(np.abs(np.abs(A[:,0])-xn)<.009)&(z>F.zs)&(z<nz)&(F.wh<.5)]; top_=top_[top_[:,2].argmax()]
    if k['nape'] is not None:                                                                # at the sides: where the shoulder lies `side` lower than the neckline behind
        ax_=np.abs(A[:,0]); b=(z>F.zs)&(z<F.zs+k['neck'][1]+.05)&(F.wh<.5)&(F.wa<.5); q_=[A[b&(np.abs(ax_-x)<.007)] for x in np.arange(.045,.130,.003)]; q_=[q[q[:,2].argmax()] for q in q_ if len(q)]; h_=F.zs+k['neck'][1]-k['side']; low_=[q for q in q_ if (q[2]<=h_ and abs(q[0])>.050) or abs(q[0])>xn+.002]; top_=low_[0] if low_ else q_[-1]; print(f"   neckline: front {k['neck'][0]*1000:.0f}, behind {k['neck'][1]*1000:.0f}, at the sides {(top_[2]-F.zs)*1000:.0f} mm above the shoulder joint, {abs(top_[0])*1000:.0f} mm from the middle",flush=True)
    dl=max(0.,float((top_-a_)@nn)); field0=lambda X:smin((X-a_)@nn-dl*(np.abs(X[:,0])/abs(top_[0]))**2.2,abs(top_[0])+.003-np.abs(X[:,0]),.012); zv=F.zs+k['neck'][0]-k['vee']; vk=abs(top_[0])*.96/max(F.zs+.045-zv,.01); field=field0 if not k['vee'] else (lambda X:np.maximum(field0(X),np.where(X[:,1]<F.mid(np.minimum(X[:,2],F.zs)),smin((X[:,2]-zv)*vk-np.abs(X[:,0]-k['slit']*np.clip(1-(X[:,2]-zv)/.16,0,1)),abs(top_[0])+.003-np.abs(X[:,0]),.012),-1.)))          # it ends AT the edge of the fronts and not in the middle of the chest: a strip of the upper front would stay standing beside it like a horn;                # the neckline: low in front, higher behind, close to the neck at the sides
    p=Piece(F,(field(A)<.05)&(F.wh<.75)&(arm|(z>zcut-.04))&(~arm|(s_<end+.045)),k['level']); p.carve(field)
    if k['corner']:
        ro=k['corner']; round_c=lambda X:np.where((X[:,1]<F.mid(np.clip(X[:,2],F.zc,F.zs)))&(near(F.tree,X,F.wa,3)<.3),np.where(X[:,2]>zcut+ro,-np.abs(X[:,0]-k['slit'])-.003,np.where(np.abs(X[:,0]-k['slit'])>=ro,zcut-X[:,2]-.003,np.hypot(ro-np.abs(X[:,0]-k['slit']),zcut+ro-X[:,2])-ro)),-.05); p.carve(round_c)
    is_arm=lambda X:near(F.tree,X,F.wa,3)>.5; p.cut((0,0,zcut),(0,0,-1),lambda X:~is_arm(X)&(X[:,2]<zcut+.05))
    for x in 'LR' if k['sleeve'] else '': q=F.ax[x]; c=q.put(np.array([end]),np.zeros(1),np.zeros(1))[0]; c2=q.put(np.array([end+.01]),np.zeros(1),np.zeros(1))[0]; p.cut(c,un(c2-c),lambda X,x=x:is_arm(X)&((X[:,0]>0)==(x=='L'))&(q.at(X)[0]>end-.06))
    armhole=lambda X:np.where(np.abs(X[:,0])>F.xs-.10,smin((np.abs(X[:,0])-(F.xs+k['drop']-.004)+.22*(F.zs-X[:,2]))/1.024,X[:,2]-(F.zs-.178),.085),-.05)
    if not k['sleeve']: p.carve(armhole)          # a vest: the armholes, round below the arm
    if k['opening'] or k['buttons'] is not None: p.slit((k['slit'],0,0),(1,0,0),lambda X:(X[:,1]<F.mid(X[:,2]))&(np.abs(X[:,0]-k['slit'])<.035)&(near(F.tree,X,F.wa,3)<.3))
    hole=lambda X:np.abs(X[:,0])-(F.xs+k['drop'])+.22*np.maximum(F.zs-.03-X[:,2],0)*(X[:,2]>F.zs-.2)
    if k['sleeve'] and k['seams']=='set' and k['level']>1: p.line(hole,lambda X:(near(F.tree,X,F.wa,3)>.03)&(near(F.tree,X,F.wa,3)<.985))          # the armhole
    p.done(); p.F_zs=F.zs; V=p.V; L=V[:,0]>0; p.s=np.zeros(p.n); p.ph=np.zeros(p.n); p.ra=np.zeros(p.n)
    for x,m in(('L',L),('R',~L)): p.s[m],p.ph[m],p.ra[m]=F.ax[x].at(V[m])
    slit=k['slit']; p.right=np.zeros(p.n,bool)                                                     # the two edges of the slit lie on the same line: which side a point belongs to
    if k['opening'] or k['buttons'] is not None:
        c=np.zeros(p.n); np.add.at(c,[i for f in p.F for i in f],[v for f in p.F for v in [V[f][:,0].mean()]*len(f)]); q=np.zeros(p.n); np.add.at(q,[i for f in p.F for i in f],1.); p.right=(c/q)<slit
    p.th,_=F.polar(V); at_=np.abs(V[:,0]-slit)<2e-5; p.th=np.where(at_&p.right&(np.abs(p.th)<1),np.minimum(p.th,np.arctan2(slit,.12))-.002,np.where(at_&~p.right&(np.abs(p.th)<1),p.th+.002,p.th))
    zg=np.linspace(hem-.03,F.zs+.03,60); Cc=F.chest+k['ease'][0]; Cw=(1-k['fitted'])*(Cc+k['ease'][1]-k['ease'][0])+k['fitted']*(F.waist+k['ease'][1]); Ch=max(F.round_(max(hem,F.zc))+k['ease'][2],(1-k['fitted'])*(Cc-.03)); C=np.interp(zg,[hem,F.zw,F.zs-.21],[Ch,Cw,Cc]); C=gaussian_filter1d(C,2.); zz=V[:,2]; e=np.maximum(k['over']+.002,(np.interp(zz,zg,C)-F.round_(zz))/(2*np.pi)); u=ss(F.zs-.17,F.zs-.01,zz); e=e*(1-u)+k['over']*u
    rg=F.belt(p.th,zz)+e
    if k['hang']: rh=hangs(F,layers,k['hang'],zcut,k['taper'])(p.th,zz); rg=np.maximum(rg,rh*(1-u)+rg*u)
    zn=np.where((zz<F.zw)&(hem<zcut),F.zw-(F.zw-zz)*(F.zw-hem)/(F.zw-zcut),zz); T_=np.stack([np.sin(p.th)*rg,F.mid(zz)-np.cos(p.th)*rg,zn],1)
    trunk=(p.wa<.06)&(np.abs(p.N[:,2])<.55)&(zz<F.zs-.012); tube=(p.wa>.8)&(p.s>.06); top=(zz>F.zs-.02)&(p.N[:,2]>.35)&(p.s<.02)&~trunk; D=p.N*k['over']; D[trunk]=(T_-V)[trunk]
    g=limb_width(p,p.s,p.ra,p.wa>.8,end) if k['sleeve'] else (lambda q:0*q); cz=np.interp(p.s,[0,F.arm,end] if end>F.arm else [0,end*.5,end],np.array(k['arm'])/(2*np.pi)); 
    if k['cuff']: cz=np.where(p.s>end-k['cuff'],k['cuffease']/(2*np.pi),cz)
    rs=np.maximum(p.ra+k['over'],g(p.s)+cz); lay=np.maximum(cz-k['over'],0)*k['lay']*(1-.45*ss(F.arm*.8,F.arm*1.3,p.s))*(ss(k['cuff']+.002,k['cuff']+.09,end-p.s) if k['cuff'] else 1.)          # a sleeve lies on the arm above and outside, its spare width hangs free below: laid evenly around the arm it would bulge at the shoulder like a puffed sleeve
    for x,m in(('L',L&tube),('R',~L&tube)): q_=F.ax[x]; t_=np.stack([np.interp(p.s[m],q_.l,q_.T[:,i]) for i in range(3)],1); dn=np.array([0,0,-1.])-t_*(-t_[:,2])[:,None]; D[m]=q_.put(p.s[m],p.ph[m],rs[m])+un(dn)*lay[m][:,None]-V[m]
    D=spread(p,D,trunk|tube|top); R0=p.even(V+D,5,.4,p.b); p.R0=R0; W=F.W.copy(); bad=[i for i,n in enumerate(F.names) if n.startswith(('finger','metacarpal'))]; Wg=near(F.tree,V,W); Wg[:,bad]=0; [(Wg.__setitem__((slice(None),b_),Wg[:,b_]+Wg[:,a_]),Wg.__setitem__((slice(None),a_),0.)) for x_ in 'LR' for a_,b_ in[(F.names.index('wrist.'+x_),F.names.index('lowerarm02.'+x_))]]          # a sleeve turns with the forearm, never with the hand: it would be wrung at the wrist
    Wg/=np.maximum(Wg.sum(1,keepdims=True),1e-6); Wg=p.even(Wg,12,.5); p.Wg=Wg/Wg.sum(1,keepdims=True)
    q=R0.copy()
    if k['opening']:
        o=np.interp(zz,[hem,F.zw,F.zs+k['neck'][0]],k['opening'][::-1]) if k['buttons'] is None else k['opening'][0]*np.clip(1-(F.zs+k['neck'][0]-zz)/max(k['buttons'],.01),0,1); sg=np.where(p.right,-1,1)
        if k['away'] and k['last'] is not None: o=o+k['away']*np.clip((F.zs+k['neck'][0]-k['last']-.012-zz)/max(F.zs+k['neck'][0]-k['last']-hem,.02),0,1)**1.3          # below the last button the fronts fall apart
        th=np.where(np.abs(p.th)<1.5,p.th+sg*o/.17*np.clip(1-np.abs(p.th)/1.45,0,1)*(p.wa<.5),p.th); r=np.hypot(R0[:,0],R0[:,1]-F.mid(zz)); m=(p.wa<.3)&(zz<F.zs+.06)&(np.abs(p.th)<1.5); q[m]=np.stack([np.sin(th)*r,F.mid(zz)-np.cos(th)*r,R0[:,2]],1)[m]
    P=F.pose(q,p.Wg); Rs=R0.copy(); f_=ss(.05,.12,p.s)*(p.wa>.5)
    for x,m in(('L',L&(f_>0)),('R',~L&(f_>0))): s2,ph,r=F.ax[x].at(R0[m]); Rs[m]=F.ax[x].put(s2+k['longer'][0]*np.maximum(s2-.05,0)*f_[m],ph,r)
    m=p.wa<.3; Rs[m,2]=F.zs-(F.zs-Rs[m,2])*np.where(Rs[m,2]<F.zs,1+k['longer'][1],1.)
    p.at0=np.where((V[:,1]<F.mid(zz))&(p.wa<.5),V[:,0]-slit,.3); p.loop=p.loops(); nk=np.nonzero(p.b&(np.abs(field(V))<4e-4)&(p.wa<.5))[0]; p.neck=cKDTree(R0[nk]).query(R0)[0]; p.neckline=nk; pins=np.clip((.034-p.neck)/.022,0,1)*(.95 if not k['opening'] else 1.)
    if k['opening']: pins=np.maximum(pins*ss(-.02,.03,V[:,1]-front-.03),np.clip((.055-p.neck)/.03,0,1)*(p.N[:,2]>.2)*.8)
    if k['cuff']: pins=np.maximum(pins,.96*(p.wa>.5)*ss(k['cuff']+.012,k['cuff']-.012,end-p.s))                              # cuffs hold on the wrist, the spare length gathers above them
    ties=[]
    if k['buttons'] is not None:
        r_=np.nonzero(at_&p.right&p.b)[0]; l_=np.nonzero(at_&~p.right&p.b)[0]; d,j=cKDTree(V[l_]).query(V[r_]); p.pairs=[(int(a),int(l_[b])) for a,b,c in zip(r_,j,d) if c<1e-4]; ties=[t for t in p.pairs if p.neck[t[0]]>k['buttons']-k['vee'] and (k['last'] is None or V[t[0],2]>F.zs+k['neck'][0]-k['last']-.014)]
    p.k=k; p.X=cloth_sim(p,P,Rs,pins,layers,body_o,under,k['stuff'],k['frames'],ties,start=k['start']); w_=(chest(F,V)*(p.wa<.25)*~p.b)[:,None]*.5                # no small relief on the chest of anybody: only wide soft folds stay
    for _ in range(26 if k['level']==1 else 90): p.X=p.X+w_*((p.M@p.X)/p.deg[:,None]-p.X)
    if k['tailor']: tailored(p,P,k['tailor'],ss(.03,.10,p.s)*ss(.35,.8,p.wa),layers)
    if k['calm']: tailored(p,P,k['calm'],ss(.55,.25,p.wa)*ss(F.zs-.01,F.zs-.10,zz),layers,260)          # the trunk: no skirt of narrow pleats, only wide soft folds
    if k['level']>1: no_crumples(p,k['stuff'],layers)
    if k['pad'] and k['level']>1:          # shoulders that are padded (weight, thickness) and a lined trunk (weight): no ripples
        w1=ss(F.zs-.18,F.zs-.08,zz)*ss(.20,.08,p.s)*k['pad'][0]; w2=ss(.55,.25,p.wa)*ss(F.zs-.06,F.zs-.14,zz)*ss(.006,.045,np.abs(p.at0))*ss(hem+.004,hem+.045,zz)*k['pad'][2]; padded(p,np.maximum(w1,w2),np.where(w1>=w2,k['pad'][1],.002),layers)
    if k['buttons'] is not None and k['level']>1: tailored(p,P,1.,ss(.10,.05,np.abs(p.at0))*ss(k['buttons']+.055,k['buttons']+.01,p.neck)*(p.wa<.5),layers,200)          # the open edges below the collar run straight
    if k['sleeve']>1.5: e_=p.X-P; c_=P+e_*np.minimum(1,.45*cz/np.maximum(np.linalg.norm(e_,axis=1),1e-9))[:,None]; w_=(ss(end-.13,end-.06,p.s)*ss(.5,.8,p.wa))[:,None]; p.X=p.X*(1-w_)+c_*w_          # the end of a long sleeve stands clear of the wrist all around: the oval wrist turns inside it with every movement of the hand
    # what the finishing needs to know: distances from hems and seams in metres
    sl=ss(0,1,np.zeros(1)); p.is_sleeve=(np.abs(V[:,0])>F.xs+k['drop'])&(p.wa>.3); p.at={}; p.at['hem']=np.where(p.wa>.5,end-p.s,zn-hem); p.at['neck']=p.neck; p.at['hem']=np.minimum(p.at['hem'],np.where((zz>F.zs-.24)&(np.abs(V[:,0])>F.xs-.10),np.maximum(-armhole(V),0),.3)) if not k['sleeve'] else p.at['hem']; p.at['front']=np.where((V[:,1]<F.mid(zz))&(p.wa<.4),np.abs(V[:,0]-slit),.3) if(k['opening'] or k['buttons'] is not None) else np.full(p.n,.3)
    if k['corner']: p.at['hem']=np.where(p.wa>.5,p.at['hem'],np.minimum(p.at['hem'],np.maximum(-round_c(V),0)+(np.abs(V[:,0]-slit)>k['corner']*1.02)*.3+(zz>zcut+k['corner'])*.3))
    if k['opening'] or k['buttons'] is not None: p.at['front']=np.where(at_&(V[:,1]<F.mid(zz)),1e-5,p.at['front'])          # without a sign: with one, a false seam ran down the middle of every back
    p.at['side']=np.where(p.wa>.5,wrap(p.ph-np.pi)*rs,np.sign(p.th)*0+(np.abs(p.th)-np.pi/2)*rg); p.at['armhole']=np.where((zz>F.zs-.30)|(p.wa>.5),np.abs(V[:,0])-(F.xs+k['drop'])+.22*np.maximum(F.zs-.03-zz,0)*(zz>F.zs-.2),-.3) if k['seams']=='set' else np.full(p.n,.3); p.at['shoulder']=only((zz>F.zs-.03)&(p.wa<.75),V[:,1]-F.mid(zz)+.012)
    if k.get('yoke'):                                                                        # no seam on top of the shoulder: the yoke lies over it, sewn on a little in front (measured from the ridge) and straight across the back
        ax_=np.abs(V[:,0]); ym=F.mid(zz); r_=np.nonzero((np.abs(V[:,1]-ym)<.012)&(zz>F.zs-.03)&(p.wa<.75))[0]; r_=r_[np.argsort(ax_[r_])]; zt=np.interp(ax_,ax_[r_],gaussian_filter1d(zz[r_],max(len(r_)/30.,1.),mode='nearest')); fy,by=k['yoke']
        p.at['shoulder']=only((zz>F.zs-.10)&(p.wa<.75),np.where(V[:,1]>F.mid(np.minimum(zz,F.zs)),zz-(F.zs+by),fy-np.hypot(V[:,1]-ym,zt-zz)))
    if k.get('spine'): p.at['middle']=only((V[:,1]>F.mid(np.minimum(zz,F.zs)))&(p.wa<.5)&(zz<F.zs+.08),V[:,0])
    # threads: across and along, one flat field for front, back and each sleeve
    rc=Cc/(2*np.pi); z0=F.zs-.07; src=np.nonzero(np.abs(R0[:,2]-z0)<.007)[0]; up=R0[:,2]>z0; from_=dr.coo_matrix((np.linalg.norm(R0[p.E[:,0]]-R0[p.E[:,1]],axis=1),(p.E[:,0],p.E[:,1])),shape=(p.n,)*2); from scipy.sparse.csgraph import dijkstra; geo=dijkstra(from_,directed=False,indices=src,min_only=True); along=np.where(up,z0+geo*.95,zn); h=ss(F.zs-.15,F.zs-.04,zz); fr=np.abs(p.th)<np.pi/2
    f_i=np.concatenate(p.F); f_n=np.array([len(f) for f in p.F]); f_s=np.r_[0,np.cumsum(f_n)[:-1]]; mean=lambda a:np.add.reduceat(np.asarray(a,float)[f_i],f_s)/f_n; own=np.repeat(np.arange(len(f_n)),f_n); arm_f=mean(p.at['armhole'] if k['seams']=='set' else p.wa-.5)*1.>0; arm_f&=mean(p.wa)>.3; cx_=mean(V[:,0]); a0=np.arctan2(mean(np.sin(p.th)),mean(np.cos(p.th))); front_f=np.abs(a0)<np.pi/2; part=np.where(arm_f,np.where(cx_>0,2,3),np.where(front_f,0,1)); p.part=part; pc=part[own]
    t_=a0[own]+wrap(p.th[f_i]-a0[own]); b0=np.arctan2(mean(np.sin(p.ph)),mean(np.cos(p.ph))); f2=b0[own]+wrap(p.ph[f_i]-b0[own]); x_=V[f_i,0]*1.10; tb=np.where(pc==1,np.sign(a0[own])*np.pi-t_,t_)                      # the back is seen from behind, middle at 0
    p.UV=np.stack([np.where(pc>1,f2*(float(np.median(rs[tube])) if tube.any() else .06),tb*rc*(1-h[f_i])+x_*h[f_i]*np.where(pc==1,1,1)),np.where(pc>1,p.s[f_i],along[f_i])],1); p.own=own; p.f_i=f_i; p.f_n=f_n; p.f_s=f_s; p.k=k; p.end=end; p.hemz=hem; p.dom=np.where(part>1,part,0); p.UVd=np.stack([np.where(pc>1,p.UV[:,0],np.where(pc==1,t_*rc*(1-h[f_i])+x_*h[f_i],p.UV[:,0])),p.UV[:,1]],1); return p
LEGS=dict(start=None,fine=14,waist=.075,tilt=.028,legs=(.62,.47,.42),hem=.045,ease=(.012,.06),longer=.022,stuff='twill',frames=45,level=1,over=.003,tailor=.45,crease=0.)
def trousers(F,body_o,under,layers,ground,**kw):
    """trousers and shorts. waist: height of the waistband in front above the hip joint (behind: tilt higher); legs: way around the leg at the crotch, the knee, the hem; hem: height above the ground (ground: z of the sole on the stand); ease: spare cloth at waistband and hips; longer: too long by this share"""
    k={**LEGS,**kw}; A=F.A; z=A[:,2]; side=A[:,0]>0; s_=np.where(side,F.lx['L'].at(A)[0],F.lx['R'].at(A)[0]); full=F.thigh+F.shin; ez=ground+k['hem']; an=F.J['foot.L'][2]; end=full-(ez-an) if ez>=an-.0 else full+(an-ez); cut=min(end,full-.015); a_=np.array([0,-.10,F.zh+k['waist']]); b_=np.array([0,.10,F.zh+k['waist']+k['tilt']]); nn=un(np.array([0,-(b_-a_)[2],(b_-a_)[1]]))
    p=Piece(F,((A-a_)@nn<.045)&(F.wa<.3)&((s_<cut+.035)|(z>F.zc)),k['level']); p.cut(a_,nn,lambda X:X[:,2]>F.zh)
    for x in 'LR': q=F.lx[x]; c=q.put(np.array([cut]),np.zeros(1),np.zeros(1))[0]; c2=q.put(np.array([cut+.01]),np.zeros(1),np.zeros(1))[0]; p.cut(c,un(c2-c),lambda X,x=x:((X[:,0]>0)==(x=='L'))&(X[:,2]<F.zc-.10)&(q.at(X)[0]>cut-.06))
    p.done(); V=p.V; L=V[:,0]>0; p.s=np.zeros(p.n); p.ph=np.zeros(p.n); p.ra=np.zeros(p.n)
    for x,m in(('L',L),('R',~L)): p.s[m],p.ph[m],p.ra[m]=F.lx[x].at(V[m])
    zz=V[:,2]; p.th,_=F.polar(V); sc=F.zh-F.zc; top=(a_-V)@nn; e=np.interp(top,[0,.035,.10,.30],[k['ease'][0],k['ease'][0]+.004,k['ease'][1],k['ease'][1]])/(2*np.pi); rg=F.belt(p.th,zz)+np.maximum(e,.002); hip=zz>F.zc+.035; leg=(p.s>sc+.075)&(zz<F.zc-.02); D=p.N*k['over']*1.5; D[hip]=(np.stack([np.sin(p.th)*rg,F.mid(zz)-np.cos(p.th)*rg,zz],1)-V)[hip]
    ci=np.interp(p.s,[sc+.05,F.thigh,cut],k['legs'])/(2*np.pi); rs=np.maximum(p.ra+k['over']+.002,ci); s2=np.where(p.s>F.thigh,F.thigh+(p.s-F.thigh)*(end-F.thigh)/(cut-F.thigh),p.s)
    for x,m in(('L',L&leg),('R',~L&leg)): D[m]=F.lx[x].put(s2[m],p.ph[m],rs[m])-V[m]
    D=spread(p,D,hip|leg,220); R0=p.even(V+D,6,.4,p.b); sg=np.where(L,1,-1); m=(zz<F.zc-.005); R0[m,0]=sg[m]*np.maximum(R0[m,0]*sg[m],.003); p.R0=R0; W=near(F.tree,V,F.W); lx=[i for i,n in enumerate(F.names) if n.endswith('.R')]; rx=[i for i,n in enumerate(F.names) if n.endswith('.L')]; ft={x_:[i for i,n in enumerate(F.names) if n.startswith(('foot','toe')) and n.endswith('.'+x_)] for x_ in 'LR'}; fw={x_:W[:,ft[x_]].sum(1) for x_ in 'LR'}; W[:,[i for i,n in enumerate(F.names) if n.startswith(('foot','toe','upperarm','lowerarm','wrist','metacarpal','finger','clavicle','shoulder'))]]*=0
    for x_ in 'LR': W[:,F.names.index('lowerleg02.'+x_)]+=.5*fw[x_]; W[:,F.names.index('foot.'+x_)]+=.5*fw[x_]          # the hem lies on the shoe: when the foot bends it tilts half the way with it, otherwise the shoe comes through
    W/=np.maximum(W.sum(1,keepdims=True),1e-6); W=p.even(W,12,.5); p.Wg=W/W.sum(1,keepdims=True)
    P=F.pose(R0,p.Wg); Rs=R0.copy()
    for x,m in(('L',L&leg),('R',~L&leg)): a,b,c=F.lx[x].at(R0[m]); Rs[m]=F.lx[x].put(a+k['longer']*np.maximum(a-sc-.05,0),b,c)
    p.top=np.maximum(top,0); pins=np.clip((.050-p.top)/.016,0,1); p.k=k; p.X=cloth_sim(p,P,Rs,pins,layers,body_o,under,k['stuff'],k['frames'],start=k['start']); cr=k['crease']*(np.exp(-(wrap(p.ph)*rs/.0075)**2)+np.exp(-(wrap(p.ph-np.pi)*rs/.0075)**2)-.18)*ss(sc+.07,sc+.20,p.s)
    if k['tailor']: tailored(p,P,k['tailor'],ss(sc+.06,sc+.15,p.s)*(zz<F.zc-.01),layers,crease=cr if k['crease'] and k['level']>1 else None)
    q=settle(p,p.X,[(t_,o_+.0055) for t_,o_ in layers],3); w=ss(ground+.17,ground+.12,p.X[:,2])[:,None]; p.X=p.X*(1-w)+q*w          # room for the shoe, whose tip moves in every step
    gap=np.full(p.n,9.); dn=np.zeros((p.n,3)); near_=np.nonzero(p.top<.095)[0]                                                   # button and belt close the waistband: it lies on what is tucked in, not a finger's breadth away from it
    tight_=[(t_,o_ if j==0 else min(o_,.0022)) for j,(t_,o_) in enumerate(layers)]; more=.0024*np.exp(-(p.th/.17)**2)*(len(layers)>1)              # a tucked shirt lies flat under it; only its row of buttons in front needs room
    for t_,o_ in tight_:
        for i in near_:
            l_,m_,_,_=t_.find_nearest(Vector(p.X[i]),.05)
            if l_ is not None:
                h_=float((p.X[i]-np.array(l_))@np.array(m_))-o_-more[i]
                if h_<gap[i]: gap[i]=h_; dn[i]=m_
    gap=np.where(gap<8,np.clip(gap-.0009,0,.03),0)*ss(.092,.046,p.top); print(f'   waistband pulled in by {1000*np.median(gap[p.top<.035]):.1f} mm, most {1000*gap.max():.1f} mm'); q=p.X-p.even(dn*gap[:,None],5,.5); q=settle(p,q,[(t_,o_+.0007) for t_,o_ in tight_],2); w=ss(.10,.075,p.top)[:,None]; p.X=p.X*(1-w)+q*w
    hl=ss(F.zc+.03,F.zc-.05,zz); o1=np.abs(p.th)-np.pi/2; o2=wrap(p.ph-np.pi/2); k_=(1-ss(.055,.10,np.hypot(V[:,0],V[:,1]-F.mid(zz))))*ss(F.zc+.09,F.zc+.05,zz); o1=o1*(1-k_)+np.where(o2<0,-1.,1.)*np.pi/2*k_          # between the legs front and back meet at the inner seam. Without this the cloth there ran once across the whole front in the picture and drew a false seam over both thighs
    u1=o1*float(F.hips+k['ease'][1])/(2*np.pi); u2=o2*rs; U=u1*(1-hl)+u2*hl; lh=ss(F.zc+.05,F.zc-.13,zz); ln=(F.zh-zz)*(1-lh)+s2*lh; p.at=dict(hem=np.where(leg,end-s2,.5),top=p.top,side=U,inner=only(p.s>sc+.03,wrap(p.ph+np.pi/2)*rs),middle=only(zz>F.zc-.03,V[:,0]),front=np.where(np.abs(p.th)<np.pi/2,1.,-1.)); p.is_sleeve=np.zeros(p.n,bool)
    f_i=np.concatenate(p.F); f_n=np.array([len(f) for f in p.F]); f_s=np.r_[0,np.cumsum(f_n)[:-1]]; mean=lambda a:np.add.reduceat(np.asarray(a,float)[f_i],f_s)/f_n; own=np.repeat(np.arange(len(f_n)),f_n); left=mean(V[:,0])>0; big=np.where(np.maximum.reduceat(U[f_i],f_s)-np.minimum.reduceat(U[f_i],f_s)>.16,True,False); um=np.where(big,np.sign(mean(U)+1e-9)*np.maximum.reduceat(np.abs(U[f_i]),f_s),mean(U)); c_=U[f_i]; w=2*np.pi*rs[f_i]; c_=np.where(big[own]&(np.sign(c_)!=np.sign(um[own])),c_+np.sign(um[own])*w,c_); fr=um<0; p.part=np.where(left,np.where(fr,0,1),np.where(fr,2,3)); p.dom=np.where(left,0,1); p.UVd=np.stack([c_,-ln[f_i]],1); p.UV=p.UVd.copy(); p.own=own; p.f_i=f_i; p.f_n=f_n; p.f_s=f_s; p.k=k; p.end=end; p.loop=p.loops(); return p
# ---- finishing: thickness, collars, pockets, buttons, zips ----
LINES=('hem','neck','front','side','armhole','shoulder','top','inner','middle','patch','inside','band','run','low')
def normals(V,F):
    f=np.array([q if len(q)==4 else [*q,q[-1]] for q in F if len(q)<=4]+[q[:4] for q in F if len(q)>4]); n=np.cross(V[f[:,2]]-V[f[:,0]],V[f[:,3]]-V[f[:,1]]); N=np.zeros_like(V); [np.add.at(N,f[:,i],n) for i in range(4)]; return un(N)
class Flat:
    """finds the place on the hung cloth that belongs to a point of its threads (metres across, metres along, field)"""
    def __init__(s,p,X,N):
        T=[];C=[]
        for i,f in enumerate(p.F):
            a=p.f_s[i]
            for j in range(1,len(f)-1): T.append((f[0],f[j],f[j+1])); C.append((a,a+j,a+j+1))
        s.T=np.array(T); C=np.array(C); d=p.dom[p.own[C[:,0]]].astype(float); uv=p.UVd[C]
        if hasattr(p,'is_sleeve') and 'legs' not in p.k: a_=np.abs(p.th[s.T]).max(1); d=np.where((d==0)&(a_>2.)&(p.wa[s.T].max(1)<.3),9.,d)                       # what lies at the back never takes a button or a zip of the front
        s.uv=uv; q=np.concatenate([uv,np.repeat(d[:,None,None]*10,3,1)],2).reshape(-1,3); s.tree=BVHTree.FromPolygons(q.tolist(),[(3*i,3*i+1,3*i+2) for i in range(len(T))]); s.X,s.N,s.W=X,N,p.Wg; s.far=0.
    def __call__(s,u,v,dom):
        u,v=np.broadcast_arrays(np.asarray(u,float),np.asarray(v,float)); sh=u.shape; I=np.zeros(u.size,int); B_=np.zeros((u.size,3)); 
        for k,(a,b) in enumerate(zip(u.ravel(),v.ravel())):
            l,_,i,d=s.tree.find_nearest((a,b,dom*10.)); A,B1,C=s.uv[i]; e1,e2,q=B1-A,C-A,np.array([l.x,l.y])-A; D=e1[0]*e2[1]-e1[1]*e2[0]; D=D if abs(D)>1e-12 else 1e-12; x=(q[0]*e2[1]-q[1]*e2[0])/D; y=(e1[0]*q[1]-e1[1]*q[0])/D; I[k]=i; B_[k]=(1-x-y,x,y); s.far=max(s.far,d)
        t=s.T[I]; f=lambda A:(A[t]*B_[...,None]).sum(1); return f(s.X).reshape(*sh,3),un(f(s.N)).reshape(*sh,3),f(s.W).reshape(*sh,-1)
class Sewn:
    """a garment with everything that is sewn onto it"""
    def __init__(s,p,X):
        s.p=p; X=s.even_edges(p,X); s.t=STUFF[p.k['stuff']][3]*1e-3; s.hemw=p.k.get('hemw',.02); two=np.maximum(ss(s.hemw+.004,s.hemw-.003,p.at['hem']),ss(.016,.010,p.at['neck'])*(not p.k.get('collar')) if 'neck' in p.at else 0); two=np.maximum(two,ss(.040,.033,p.at['top'])*1.4 if 'top' in p.at else 0)
        if p.k.get('cuff'): two=np.maximum(two,ss(p.k['cuff']+.002,p.k['cuff']-.005,p.at['hem'])*p.is_sleeve)
        N=normals(X,p.F); X=X+N*(s.t*.7*two)[:,None]
        if 'pairs' in p.__dict__: X=X+N*(s.t*1.5*ss(.030,.022,np.abs(p.at['front']))*(p.right==(p.k['slit']>0)))[:,None]                  # the side with the buttonholes lies on top
        if p.k.get('roll'): e=p.at['hem']; X=X+N*(p.k['roll']*p.is_sleeve*ss(p.k['cuff']+.004,p.k['cuff']-.004,e)*(.35+.65*ss(-.002,.012,e)))[:,None]          # the sleeve is rolled up
        s.X=X; s.N=normals(X,p.F); s.P=[]; s.flat=Flat(p,*s.soft_field(p,X,s.N)); s.tree=dr.tree_of(X,p.F); s.add(X,p.F,p.UV,p.part,p.Wg,0,p.at); s.next=20; s.two=two
    def add(s,V,F,UV,part,W,mat=0,at={},under=0):
        """V points, F faces, UV thread metres per corner of the faces, part: number of the flat field, W weights, mat: number of the material"""
        n=len(V); s.P.append(dict(V=np.asarray(V,float),F=F,UV=np.asarray(UV,float),part=np.broadcast_to(part,len(F)).astype(int),W=W,mat=np.broadcast_to(mat,len(F)).astype(int),under=np.broadcast_to(under,len(F)).astype(int),at={k:np.broadcast_to(np.asarray(at.get(k,0. if k=='inside' else .3),float),n) for k in LINES}))
    def outward(s,X,N):
        """for the points of the open edges: the direction straight away from the cloth, across the edge. (The mean of the neighbours points to and fro along the edge: it made every thick edge look frayed)"""
        p=s.p; out=un(X-(p.M@X)/p.deg[:,None]); out=un(out-N*(out*N).sum(1,keepdims=True))
        for L in (p.loop if hasattr(p,'loop') else p.loops()):
            if len(L)<4: continue
            n=N[L]; n=un(n+.5*(np.roll(n,1,0)+np.roll(n,-1,0))); c=X[L]; d=un(np.cross(n,np.roll(c,-1,0)-np.roll(c,1,0))); d=d*np.sign((d*out[L]).sum() or 1.)
            for _ in range(3): d=un(d+.5*(np.roll(d,1,0)+np.roll(d,-1,0)))
            out[L]=un(d-n*(d*n).sum(1,keepdims=True))
        return out
    @staticmethod
    def along(p,name,period,which,start):
        """for ribbed bands: how far along its open edge the nearest place of an edge lies, in whole ribs all around (at['run']), and how far away that edge is (at[name]). which(points of a loop): does this loop get a band; start(points): the place where the counting begins, as an index"""
        run,best=np.zeros(p.n),np.full(p.n,.3)
        for L in (p.loop if hasattr(p,'loop') else p.loops()):
            if len(L)<12 or not which(p.R0[L]): continue
            c=np.roll(p.R0[L],-int(start(p.R0[L])),0); c=np.r_[c,c[:1]]; l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]; k=np.r_[True,np.diff(l)>1e-6]; n=int(l[-1]/.0004); g=np.arange(n)*l[-1]/n; c=np.stack([gaussian_filter1d(np.interp(g,l[k],c[k][:,q]),12,mode='wrap') for q in range(3)],1)      # evenly laid out and calmed: a small notch in the edge would otherwise squeeze three ribs into one
            l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.r_[c,c[:1]],axis=0),axis=1))]; g=l[:-1]; d,i=cKDTree(c).query(p.R0); q=d<best; best[q]=d[q]; run[q]=(g*(max(round(l[-1]/period),1)*period/l[-1]))[i[q]]
        p.at[name],p.at['run']=best,run
    def thick(s,depth=.055):
        """the inner side of the cloth along the open edges, and a rounded edge"""
        p=s.p; X,N,t=s.X,s.N,s.t; e=np.minimum.reduce([p.at[k] if k!='front' else np.where(np.abs(p.at[k])>.29,.3,np.abs(p.at[k])) for k in('hem','neck','front','top') if k in p.at]); e=np.where(p.b,0,e); z=e<depth; ix=np.nonzero(z)[0]; re=np.full(p.n,-1); re[ix]=np.arange(len(ix)); Xi=X[ix]-N[ix]*(t*(1+.8*s.two[ix]))[:,None]; fs=[i for i,f in enumerate(p.F) if all(z[v] for v in f)]
        F=[[int(re[v]) for v in reversed(p.F[i])] for i in fs]; UV=np.concatenate([p.UV[p.f_s[i]:p.f_s[i]+p.f_n[i]][::-1] for i in fs]); s.add(Xi,F,UV,p.part[fs],p.Wg[ix],0,{'inside':np.ones(len(ix))},1)
        A={} 
        for i,f in enumerate(p.F):
            for j in range(len(f)): A[(f[j],f[(j+1)%len(f)])]=(i,p.f_s[i]+j,p.f_s[i]+(j+1)%len(f))
        be=[(int(a),int(b)) if (int(a),int(b)) in A else (int(b),int(a)) for a,b in p.BE]; bv=np.unique(np.array(be)); rb=np.full(p.n,-1); rb[bv]=np.arange(len(bv)); out=s.outward(X,N); w=(t*(1+.8*s.two))[:,None]; m=len(bv); R=np.concatenate([X[bv],X[bv]-N[bv]*w[bv]*.5+out[bv]*w[bv]*.42,X[bv]-N[bv]*w[bv]]); F=[];UV=[];pt=[]
        for a,b in be: i,ca,cb=A[(a,b)]; q,r=int(rb[a]),int(rb[b]); ua,ub=p.UV[ca],p.UV[cb]; F+=[[r,q,q+m,r+m],[r+m,q+m,q+2*m,r+2*m]]; UV+=[ub,ua,ua,ub]*2; pt+=[p.part[i]]*2
        s.add(R,F,np.array(UV),np.array(pt),np.tile(p.Wg[bv],(3,1)),0,{k:np.tile(v[bv],3) for k,v in p.at.items()})
    def slab(s,G,U,Vv,W,t,mat=0,patch=None,part=None,at={},up=None):
        """a strip of cloth with two sides: G (rows, columns, 3), U and Vv its threads"""
        W=np.asarray(W); W=W.reshape(G.shape[0],G.shape[1],-1)                                # rows, columns, bones: turning the strip over must never turn the order of the bones
        if up is not None:
            N=normals(G.reshape(-1,3),[[i*G.shape[1]+j,i*G.shape[1]+j+1,(i+1)*G.shape[1]+j+1,(i+1)*G.shape[1]+j] for i in range(G.shape[0]-1) for j in range(G.shape[1]-1)])
            if (N*np.broadcast_to(np.asarray(up,float),G.shape).reshape(-1,3)).sum()<0: G,U,Vv,W=G[:,::-1],U[:,::-1],Vv[:,::-1],W[:,::-1]; patch=None if patch is None else patch[:,::-1]
        r,c=G.shape[:2]; i,j=[q.ravel() for q in np.meshgrid(np.arange(r-1),np.arange(c-1),indexing='ij')]; F=np.stack([i*c+j,i*c+j+1,(i+1)*c+j+1,(i+1)*c+j],1); N=normals(G.reshape(-1,3),F.tolist()); P=G.reshape(-1,3); uv=np.stack([U.ravel(),Vv.ravel()],1); 
        pf=np.zeros(len(F),int); cm=np.arange(c) if abs(np.ptp(Vv,axis=1)).max()+abs(np.ptp(U,axis=1)).max()>.60 else None                     # long strips are laid out in pieces of 35 cm
        if part is None: part=s.fresh()
        cp=np.zeros(max(c-1,1),int)
        if cm is not None:
            q=Vv if np.ptp(Vv,axis=1).max()>np.ptp(U,axis=1).max() else U; m_=np.abs(q[r//2]-q[r//2][0]); cp=np.minimum((m_[1:]+m_[:-1])/2//.35,30).astype(int); s.next+=int(cp.max()); pf=cp[j]
        b=np.r_[np.arange(c),np.arange(1,r)*c+c-1,(r-1)*c+np.arange(c-2,-1,-1),np.arange(r-2,0,-1)*c]; a={'patch':patch.ravel()} if patch is not None else {}; a.update(at); w=W.reshape(len(P),-1); s.add(P,F.tolist(),uv[F].reshape(-1,2),part+pf,w,mat,a); s.add(P-N*t,F[:,::-1].tolist(),uv[F[:,::-1]].reshape(-1,2),part+pf,w,mat,a,1)
        k=len(b); k2=np.roll(np.arange(k),-1); inn=G[1:-1,1:-1].reshape(-1,3).mean(0) if min(r,c)>2 else P.mean(0); o=np.cross(P[np.roll(b,-1)]-P[np.roll(b,1)],N[b]); o=un(o); o*=np.sign(((P[b]-inn)*o).sum(1).mean()) or 1; R=np.concatenate([P[b],P[b]-N[b]*t*.5+o*t*.42,P[b]-N[b]*t]); q=np.arange(k); F2=np.concatenate([np.stack([q,q+k,k2+k,k2],1),np.stack([q+k,q+2*k,k2+2*k,k2+k],1)]); e=np.cross(R[F2[0][1]]-R[F2[0][0]],R[F2[0][3]]-R[F2[0][0]]); F2=F2 if e@o[0]>0 else F2[:,::-1]; bc=b%c; pr=cp[np.clip(np.minimum(bc,np.roll(bc,-1)),0,len(cp)-1)]; s.add(R,F2.tolist(),uv[b][F2%k].reshape(-1,2),part+np.r_[pr,pr],np.tile(w[b],(3,1)),mat,{**{q_:np.tile(np.broadcast_to(v,len(P))[b],3) for q_,v in a.items()}})
        return part
    def fresh(s): s.next+=1; return s.next
    def patch(s,dom,u0,v0,w,h,cut=0.,bulge=.002,lift=.0,on=0.,step=.009,mat=0,t=None,smooth=3,round_top=False):
        """a pocket, a flap, a label: middle (u0,v0) in thread metres, w across, h along; cut: corners taken off below; bulge: how far the middle stands off; lift: how far the lower edge stands off; on: height above the garment"""
        t=t or s.t; f=lambda L:np.unique(np.r_[0,.0014,.0034,np.linspace(.008,L-.008,max(3,int(L/step))),L-.0034,L-.0014,L]); a,b=f(w),f(h); Gu,Gv=np.meshgrid(a-w/2,b-h/2); low=(h/2+Gv); sh=np.where(low<cut,(cut-low),0) if cut else 0*Gv; k=(w/2-sh)/(w/2); de=np.minimum.reduce([Gu+w/2,w/2-Gu,Gv+h/2,h/2-Gv]); P,N,W=s.flat(u0+Gu*k,v0+Gv,dom)
        for _ in range(smooth): P[1:-1,1:-1]=.5*P[1:-1,1:-1]+.125*(P[:-2,1:-1]+P[2:,1:-1]+P[1:-1,:-2]+P[1:-1,2:]); N[1:-1,1:-1]=un(.5*N[1:-1,1:-1]+.125*(N[:-2,1:-1]+N[2:,1:-1]+N[1:-1,:-2]+N[1:-1,2:]))
        for i in np.ndindex(P.shape[:2]):
            l,n,_,_=s.tree.find_nearest(Vector(P[i]),.05)
            if l is not None: q=(Vector(P[i])-l).dot(n); P[i]+=np.array(n)*max(0,.0003-q)
        H=on+t*1.15*ss(-.0002,.0014,de)+bulge*ss(.0,min(w,h)*.45,de)+lift*ss(h*.6,0,low)**2; G=P+N*H[...,None]; s.slab(G[::-1],(u0+Gu*k)[::-1],(v0+Gv)[::-1],W[::-1],min(t,.0011),mat,de[::-1],up=N[::-1]); return G
    def button(s,dom,u,v,on,r=.0055,mat=1,seed=0):
        from placket import disc
        P,N,W=s.flat(np.array([u,u]),np.array([v,v+.012]),dom); V,F,H,G=disc(P[0]+N[0]*on,N[0],P[1]-P[0],r,seed); z=np.zeros((len(F)*4,2)); s.add(V,F.tolist(),z,-1,np.repeat(W[:1],len(V),0),mat); s.add(H,G.tolist(),np.zeros((len(G)*4,2)),-1,np.repeat(W[:1],len(H),0),mat+1)
    @staticmethod
    def even_edges(p,X):
        """every open edge (neck, fronts, hem, cuffs) runs as an even line: waves shorter than five centimetres go, corners stay, nothing gets narrower"""
        D=np.zeros_like(X); fix=np.zeros(p.n,bool)
        for L in (p.loop if hasattr(p,'loop') else p.loops()):
            if len(L)<12: continue
            c=np.r_[X[L],X[L[:1]]]; l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]; k=np.r_[True,np.diff(l)>1e-6]; n=max(int(l[-1]/.004),24); g=np.arange(n)*l[-1]/n; C=np.stack([np.interp(g,l[k],c[k][:,q]) for q in range(3)],1); C0=C.copy(); lap=lambda A:.5*(np.roll(A,1,0)+np.roll(A,-1,0))-A; S_=C.copy()
            for _ in range(8): S_=S_+.5*lap(S_)
            co=(un(np.roll(S_,-5,0)-S_)*un(S_-np.roll(S_,5,0))).sum(1)<.76; w=np.where(co|np.roll(co,1)|np.roll(co,-1),0.,1.)[:,None]
            for _ in range(60): C=C+.5*w*lap(C); C=C-.53*w*lap(C)
            d=C-C0; d*=np.minimum(1,.009/np.maximum(np.linalg.norm(d,axis=1),1e-9))[:,None]; D[L]=np.stack([np.interp(l[:-1],np.r_[g,l[-1]],np.r_[d[:,q],d[0,q]]) for q in range(3)],1); fix[L]=True
        if getattr(p,'pairs',None):                                                              # where the front is buttoned the two edges stay together
            a,b=np.array(p.pairs).T; near_=np.linalg.norm(X[a]-X[b],axis=1)<.004; a,b=a[near_],b[near_]; m_=(X[a]+D[a]+X[b]+D[b])/2; D[a]=m_-X[a]; D[b]=m_-X[b]
        return X+p.even(D,10,.8,fix)
    @staticmethod
    def soft_field(p,X,N,r=.009):
        """the cloth without its smallest folds and without the knots of its mesh, for what is sewn onto it"""
        A=np.zeros(p.n)
        for f in p.F:
            a=0.
            for j in range(1,len(f)-1): a+=np.linalg.norm(np.cross(X[f[j]]-X[f[0]],X[f[j+1]]-X[f[0]]))/2
            A[f]+=a/len(f)
        k=np.floor(X/.004).astype(np.int64); _,j=np.unique(k,axis=0,return_inverse=True); j=j.reshape(-1); m=j.max()+1; w=np.maximum(np.bincount(j,A,m),1e-12); Q=np.stack([np.bincount(j,A*X[:,q],m) for q in range(3)],1)/w[:,None]; M_=un(np.stack([np.bincount(j,A*N[:,q],m) for q in range(3)],1)); d,i=cKDTree(Q).query(X,k=48,distance_upper_bound=2.6*r); ok=np.isfinite(d); i=np.where(ok,i,0); g=np.where(ok,np.exp(-(np.where(ok,d,1.)/r)**2),0)*w[i]*np.maximum((N[:,None]*M_[i]).sum(2),0)**2; t=np.maximum(g.sum(1),1e-15)[:,None]; Xm=(g[...,None]*Q[i]).sum(1)/t; Nm=(g[...,None]*M_[i]).sum(1)/t; good=np.linalg.norm(Nm,axis=1)>.3; Nm=np.where(good[:,None],un(Nm),N); return np.where(good[:,None],X+Nm*np.clip(((Xm-X)*Nm).sum(1),-.004,.004)[:,None],X),Nm
    def edge_line(s,right):
        """the front edge of an open garment, from the neck down"""
        p=s.p; i=np.nonzero(p.b&(np.abs(p.at['front'])<1e-4)&(p.right==right))[0]; return i[np.argsort(-p.R0[i][:,2])]
    def zip_(s,mat=3,w=.0065):
        """half of an open zip along each front edge"""
        p=s.p
        for r in(True,False):
            i=s.edge_line(r); i=i[p.neck[i]>.024]; c=s.X[i]; n=s.N[i]; tn=un(np.gradient(c,axis=0)); o=np.cross(tn,n); inn=(p.M@s.X)[i]/p.deg[i][:,None]; o*=np.sign(((c-inn)*o).sum(1).mean()); u=np.array([-.004,.0,.0022,.0024,w-.0003,w]); hgt=np.array([-.0008,-.0008,-.0009,.0004,.0004,-.0009]); G=c[None]+o[None]*u[:,None,None]+n[None]*hgt[:,None,None]; l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]; s.slab(G,np.repeat(u[:,None],len(i),1),np.repeat(-l[None],6,0),np.repeat(p.Wg[i][None],6,0),.0012,mat,up=np.repeat(n[None],6,0))
    def closed(s):
        """height below which the front is buttoned (None: open all the way down)"""
        p=s.p; return None if p.k['buttons'] is None else p.F_zs+p.k['neck'][0]-p.k['buttons']
    def front_edge(s,right,step=.0065,rounds=10):
        """one front edge as an even line from the neck down: places, normals, the direction out over the edge, weights, metres from the neck"""
        p=s.p; i=s.edge_line(right); c=s.X[i]; l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]; k=np.r_[True,np.diff(l)>1e-5]; i,c,l=i[k],c[k],l[k]; n=max(int(l[-1]/step),12); g=np.linspace(0,l[-1],n); at=lambda A:np.stack([np.interp(g,l,A[:,q]) for q in range(A.shape[1])],1); C=at(c); N=at(s.N[i]); W=at(p.Wg[i]); inn=at((p.M@s.X)[i]/p.deg[i][:,None])
        for _ in range(rounds): C[1:-1]=.5*C[1:-1]+.25*(C[:-2]+C[2:]); N[1:-1]=.5*N[1:-1]+.25*(N[:-2]+N[2:])
        N=un(N); T=un(np.gradient(C,axis=0)); O=np.cross(T,N); O=un(O*(np.sign(((C-inn)*O).sum(1).mean()) or 1.)); return C,N,O,W,g
    def beside_front(s,right,u,n):
        """places on the cloth beside a front edge: u metres from the edge (rows), n columns from the neckline down to the hem, found by the threads and not by the nearest point (a fold beside the edge can not mislead it)"""
        p=s.p; uv=np.zeros((p.n,2)); uv[p.f_i]=p.UVd; sd=-1. if right else 1.; i=s.edge_line(right); i=i[np.argsort(uv[i][:,1])]; ue=lambda v:np.interp(v,uv[i][:,1],uv[i][:,0]); side=(p.right==right)&(p.th*sd>-.4)&(np.abs(p.th)<1.4)&(p.wa<.4)
        def end_(q,v0):
            d=sd*(uv[q][:,0]-ue(uv[q][:,1])); k=(d>.001)&(d<.12); q,d=q[k],d[k]; o=np.argsort(d); return (lambda x:np.interp(x,np.r_[0,d[o]],np.r_[v0,uv[q][o][:,1]])) if len(q)>2 else (lambda x:np.full(np.shape(x),v0))
        hm=np.nonzero(p.b&side&(p.at['hem']<1.5e-3))[0]; nl=p.neckline[side[p.neckline]]; v1,v0=uv[i][-1,1],uv[i][0,1]; top,bot=end_(nl,v1)(u),end_(hm,v0)(u); t=np.linspace(0,1,n); V=top[:,None]*(1-t)+bot[:,None]*t; U=ue(V)+sd*np.maximum(u,.0005)[:,None]; P,N,_=s.flat(U,V,0)          # never exactly on the edge: the other front begins at the same place
        E=np.stack([np.interp(V[0],uv[i][:,1],s.X[i][:,q]) for q in range(3)],1)
        for _ in range(4): E[1:-1]=.5*E[1:-1]+.25*(E[:-2]+E[2:])
        P=P+(E-P[0])[None]*np.exp(-u/.012)[:,None,None]
        for q in np.ndindex(P.shape[:2]):
            l,m,_,_=s.tree.find_nearest(Vector(P[q]),.02)
            if l is not None and q[0]>1: P[q]+=np.array(m)*np.clip(.0002-(Vector(P[q])-l).dot(m),0,.006)
        return P,N
    def button_strip(s,width=.030,lap=.026,on=None,z0=None):
        """the doubled strips of a shirt front. On the side that lies on top: along its own edge, from the neck down to the hem. On the other side: the cloth that goes on under the first one, seen where the front stands open"""
        p=s.p; sg=p.k['slit']>0; zb=s.closed(); on=s.t*1.0 if on is None else on
        C,N,O,W,g=s.front_edge(sg); u=np.r_[0,.0010,.0030,np.linspace(.0075,width-.0075,3),width-.0030,width-.0010,width]; G,M=s.beside_front(sg,u,len(g))
        for _ in range(6): G[1:-1,1:-1]=.5*G[1:-1,1:-1]+.125*(G[:-2,1:-1]+G[2:,1:-1]+G[1:-1,:-2]+G[1:-1,2:]); M=un(gaussian_filter(M,(1.,1.5,0),mode='nearest'))
        h=on+s.t*.9*np.interp(np.minimum(u+.0002,width-u),[0,.0012,.0030],[0,.8,1.]); G=G+M*h[:,None,None]; w=p.Wg[cKDTree(s.X).query(G.reshape(-1,3))[1]].reshape(len(u),len(g),-1); de=np.minimum(np.maximum(u,0),width-u); s.slab(G,np.repeat(u[:,None],len(g),1),np.repeat(-g[None],len(u),0),w,.0012,0,np.repeat(de[:,None],len(g),1),up=M); s.top_front=(C,N,O,W,g,on+s.t*.9)
        C,N,O,W,g=s.front_edge(not sg); dn=.0014*ss(zb+.030,zb+.004,C[:,2]) if zb is not None else np.zeros(len(g))          # down to the hem: nobody looks between the two fronts at what is worn below
        u=np.r_[-.009,-.004,0,np.linspace(.005,lap-.005,4),lap-.0015,lap]; G=C[None]+O[None]*u[:,None,None]-N[None]*(s.t*1.3+.0002+(dn[None]*np.clip((u[:,None]+.004)/.010,0,1)+.10*np.maximum(u,0)[:,None]**2/lap)[...,None])
        if zb is not None:                                                                       # where the front is closed it lies right below the cloth of the upper front, not in the straight continuation of its own
            Gu,Mu=s.beside_front(sg,np.maximum(u,0),len(g)); w_=(ss(zb+.012,zb-.020,C[:,2])[None]*np.clip((u[:,None]+.001)/.006,0,1))[...,None]; G=G*(1-w_)+(Gu-Mu*(s.t*1.3+.0012))*w_
        s.slab(G,np.repeat(u[:,None],len(g),1),np.repeat(-g[None],len(u),0),np.repeat(W[None],len(u),0),.0012,0,np.repeat((lap-u)[:,None],len(g),1),up=np.repeat(N[None],len(u),0)); s.low_front=(C,N,O,W,g)
    def under_front(s,lap=.030,low=None):
        """a jacket is buttoned over itself: the front that lies below goes on under the other one (down to the height `low`), so nothing of the shirt shows between the two edges"""
        p=s.p; sg=p.k['slit']>0; zb=s.closed(); C,N,O,W,g=s.front_edge(not sg); u=np.r_[-.028,-.018,-.009,-.004,0,np.linspace(.005,lap-.005,4),lap-.0015,lap]; G=C[None]+O[None]*u[:,None,None]-N[None]*(s.t*1.3+.0002+.10*np.maximum(u,0)[:,None]**2/lap)[...,None]
        Gu,Mu=s.beside_front(sg,np.maximum(u,0),len(g)); w_=(ss(zb+.012,zb-.008,C[:,2])[None]*np.clip((u[:,None]+.001)/.006,0,1))[...,None]; G=G*(1-w_)+(Gu-Mu*(s.t*1.3+.0012))*w_; k=np.nonzero((C[:,2]>low)&(g>.005))[0] if low is not None else np.nonzero(g>.005)[0]; k=k[:np.nonzero(np.diff(np.r_[k,9**6])>1)[0][0]+1]
        if len(k)>3:                                                                       # its upper end is a slanting line that goes on where the lapel of the other front ends: from below the own lapel (left alone it would be a step or a hook in the opening)
            g0,g1=g[k][0],g[k][-1]; gs=np.array([g0+.030*np.clip((x+.028)/(lap+.028),0,1) for x in u]); gg=gs[:,None]+(g[k]-g0)[None]*((g1-gs)/(g1-g0))[:,None]; G=np.stack([np.stack([np.interp(gg[i],g[k],G[i,k,c]) for c in(0,1,2)],1) for i in range(len(u))]); s.slab(G,np.repeat(u[:,None],len(k),1),-gg,np.repeat(W[k][None],len(u),0),.0012,0,np.minimum(np.repeat((lap-u)[:,None],len(k),1),np.minimum(g[k]-g[k][0],g[k][-1]-g[k])[None]+.0005),up=np.repeat(N[k][None],len(u),0))
    def collar(s,stand=.030,fall=.046,path=(((.42,-1.),.068),),open_=0.,mat=0,body=None,lap=0.,back=0.,over=(),on=None,flat=False,tips=None,reach=.105):
        """a turned down collar along the neckline. stand: its height behind the neck, fall: length of the turned down part behind, path: the way of the two front edges over the cloth, from the fold to the tip: ((outwards, upwards), metres) piece by piece, open_: how much lower the stand is in front;
        lap: how far the stand goes on beyond the edge of the lower front (a shirt with a button strip), back: how far behind the front edge the turned down part begins; over: collars of the layers below, which stay inside; on: what it lies on (the garment itself, or the garment with its lapels), flat: the front ends lie on the cloth like lapels.
        The stand follows the neck. The fall comes over it, hangs down as far as the neckline and then LIES on the cloth: it is laid step by step, as cloth would do it"""
        p=s.p; i=p.neckline; c0=s.X[i].mean(0); om=np.arctan2(s.X[i][:,0]-c0[0],-(s.X[i][:,1]-c0[1]))%(2*np.pi); om=np.where(p.right[i]&(om<1.2),om+2*np.pi,np.where(~p.right[i]&(om>5.2),om-2*np.pi,om)); i=i[np.argsort(om)]; c=s.X[i]; w_=p.Wg[i]
        # the first point lies on the left front edge, the last on the right one; the lower front goes on by `lap`
        sg=p.k['slit']>0; z_=np.array([0,0,1.])
        for right in(False,True):
            E=s.front_edge(right); e=un(E[0][0]-E[0][min(8,len(E[0])-1)]); q_=E[2][:4].mean(0)
            if lap and right!=sg:
                x=np.linspace(lap,lap/4,4)[:,None]; add=E[0][0]+q_*x-E[1][0]*(.0004+.10*x**2/lap); wa=np.repeat(E[3][:1],4,0)
                if right: c=np.concatenate([c,add[::-1]]); w_=np.concatenate([w_,wa])
                else: c=np.concatenate([add,c]); w_=np.concatenate([wa,w_])
            if right: eR=e
            else: eL=e
        l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]; k=np.r_[True,np.diff(l)>1e-5]; c,w_,l=c[k],w_[k],l[k]; m=141; g=np.linspace(0,l[-1],m); at=lambda A:np.stack([np.interp(g,l,A[:,q]) for q in range(A.shape[1])],1); C=at(c); W=at(w_); L=l[-1]; end=np.minimum(g,L-g)
        for _ in range(30): C[1:-1]=(C[:-2]+2*C[1:-1]+C[2:])/4
        def even(A,n):
            """soft along the neckline; the two front edges keep their direction"""
            for _ in range(n): A[...,1:-1,:]=.5*A[...,1:-1,:]+.25*(A[...,:-2,:]+A[...,2:,:])
            return A
        T=un(np.gradient(C,axis=0)); f=ss(.015,.110,end); jb=int(C[:,1].argmax()); half=np.where(np.arange(m)<jb,0,1); hs=stand*(1-open_*(1-ss(.0,.16,end))); nk=un(np.array([0,-.20,1.])); front=np.where(half[:,None]==0,eL[None],eR[None])
        if flat: nc=s.N[cKDTree(s.X).query(C)[1]]; nc=un(gaussian_filter1d(nc,3.,axis=0,mode='nearest')); front=un(np.cross(T,nc)); front*=np.sign((front*(c0-C)).sum(1,keepdims=True))          # the front ends go on in the plane of the cloth, over its edge
        up=un(front*(1-f)[:,None]+nk*f[:,None]); up=un(up-T*(up*T).sum(1,keepdims=True)); S=C+up*hs[:,None]
        # the fold runs without steps: behind and at the sides it follows a plane, so that a neckline that rises over the shoulder muscles does not lift it into wings
        A_=np.c_[S[:,1],np.ones(m)]; w2=f+.05; pl=A_@np.linalg.lstsq(A_*w2[:,None],S[:,2]*w2,rcond=None)[0]; lo,hi=C[:,2]+hs*.72,C[:,2]+hs*1.30; zt=np.clip(pl,lo,hi)
        for _ in range(80): zt[1:-1]=.5*zt[1:-1]+.25*(zt[:-2]+zt[2:])
        S[:,2]=S[:,2]*(1-f)+np.maximum(zt,C[:,2]+.6*hs)*f; S=C+even(S-C,40); print(f'   collar: stand behind {np.linalg.norm(S[jb]-C[jb])*1000:.0f} mm, at the sides {np.linalg.norm(S-C,axis=1)[end>.05].min()*1000:.0f}, in front {hs[0]*1000:.0f}; the neckline lies {(C[jb,2]-C[0,2])*1000:.0f} mm higher behind than in front, most {(C[:,2].max()-C[jb,2])*1000:.0f} mm higher at the sides than behind; length {L*1000:.0f} mm',flush=True)
        if body is not None:                                                                    # the stand lies at the neck: 5 mm away from the skin, drawn in by at most 11 mm; in front it stands open
            mv=np.zeros_like(S)
            for j in range(m):
                b,n,_,_=body.find_nearest(Vector(S[j]),.08)
                if b is not None: n=np.array(n); h=float((S[j]-np.array(b))@n); mv[j]=n*(min(.0050-h,.03) if h<.0050 else -min(h-.0050,.011)*f[j]); mv[j,2]*=.3
            S=S+even(mv,26)
        inside=[t for t in (body,*over) if t is not None]
        def clear(Q,o,least):
            """outside of the neck and of the collars below"""
            for tr,of in zip(inside,(least,*[.0034]*len(over))):
                for j in range(m):
                    b,n,_,_=tr.find_nearest(Vector(Q[j]),.035)
                    if b is not None: h=float((Q[j]-np.array(b))@np.array(n)); Q[j]+=o[j]*min(max(0.,of-h),.022)*(1. if abs(float(np.array(n)@o[j]))>.3 else 0.)
            return Q
        ce=np.array([c0[0],C[jb,1]*.45+(C[0,1]+C[-1,1])/2*.55,0.]); o=S-ce; o[:,2]=0; o=un(o); mv=clear(S.copy(),o,.0036)-S; S=S+np.maximum(even(np.linalg.norm(mv,axis=1)[None,:,None],8)[0],0)*o
        hs=np.linalg.norm(S-C,axis=1); up=un(S-C); o2=un(np.cross(T,up)); o2*=np.sign((o2*o).sum(1).mean()); o=o2; rows=[C-up*.004-o*.0006]; vr=[np.full(m,-.004)]
        for q in(.3,.65,1.): rows.append(C+(S-C)*q+o*(.0012*np.sin(np.pi*q))); vr.append(hs*q)
        G=np.array(rows); Vv=np.array(vr); de=np.minimum(np.repeat(end[None],4,0),(hs[None]-Vv)); s.slab(G,np.repeat(g[None],4,0),Vv,np.repeat(W[None],4,0),s.t*1.2,mat,np.maximum(de,0),up=np.repeat(o[None],4,0))
        # the turned down part: begins `back` behind the front edges (on the lower front: that much beyond its slit)
        b0,b1=(back if (sg or not lap) else lap-back),(back if (not sg or not lap) else lap-back); g2=np.linspace(b0,L-b1,m); re=lambda A:np.stack([np.interp(g2,g,A[:,q]) for q in range(A.shape[1])],1) if A.ndim==2 else np.interp(g2,g,A); S,o,up,T,W,hs,C=re(S),un(re(o)),un(re(up)),un(re(T)),re(W),re(hs),re(C); end=np.minimum(g2-g2[0],g2[-1]-g2); L2=g2[-1]-g2[0]
        tk=s.t*1.2; rows=[S-up*.0070-o*(tk+.0004),S-up*.0004-o*(tk+.0005),S+up*.0018-o*(tk-.0002),S+up*.0026+o*.0014,S+up*.0014+o*(.0022+.0016*ss(.004,.035,end))[:,None]]; vr=[np.full(m,-.007),np.zeros(m),np.full(m,.002),np.full(m,.004),np.full(m,.006)]; P=S-up*.0010+o*(.0028+.0025*ss(.004,.035,end))[:,None]; rows.append(P); vr.append(np.full(m,.0085))
        tip=sum(w for _,w in path); lf=np.maximum(fall,hs+.013); lf=lf+(tip-fall)*(1-np.clip(end/.15,0,1))**1.7; lf=lf if not flat else (lambda a:a*tip+(1-a)*np.maximum(fall,hs+.014+.043*np.clip(1-(end-.02)/.18,0,1)**1.2))(ss(.080,.022,end)); nf=18; cloth_=on or s.tree; sd_=np.where(np.arange(m)<m//2,1.,-1.); lead=ss(.080,.022,end)[:,None]; cw=np.cumsum([w for _,w in path])/tip; nl=o.copy()
        for _ in range(4): lf[1:-1]=.5*lf[1:-1]+.25*(lf[:-2]+lf[2:])
        ds=(lf/nf)[:,None]; d=un(-up+o*.05); of=.0026; lies=np.zeros(m)
        for q in range(1,nf+1):
            want=un(d*1.0+np.array([0,0,-1.])*.30-o*(.08*(1-lies))[:,None]); a_,b_=path[int(np.searchsorted(cw,(q-.5)/nf))][0]; way=np.stack([sd_*a_,np.zeros(m),np.full(m,float(b_))],1); way=un(way-nl*(way*nl).sum(1,keepdims=True)); want=un(want*(1-lead)+way*lead)          # near the front ends all threads run side by side along the way of the front edge: a straight edge and a real tip
            Q=P+want*ds; Q=clear(Q,o,.0060)
            for j in range(m):
                b,n,_,_=cloth_.find_nearest(Vector(Q[j]),.05)
                if b is None: continue
                n=np.array(n); h=float((Q[j]-np.array(b))@n); nl[j]=un(nl[j]*.6+n*.4)
                if h<of: Q[j]+=n*(of-h); lies[j]=min(1.,lies[j]+.5)
            Q=P+un(Q-P)*ds; Q=even(Q[None],2)[0]; d=un(.35*d+.65*un(Q-P)); P=Q; rows.append(P); vr.append(.0085+lf*q/nf)
        G=np.array(rows); V_=np.array(vr); r0=6
        for _ in range(3):                                                                      # evened out in both directions, then pushed out of the cloth again: no teeth, no waves
            A=G[r0-1:]; A[1:-1]=.5*A[1:-1]+.25*(A[:-2]+A[2:]); even(A,3)
            for r in range(r0,len(G)):
                for j in range(m):
                    b,n,_,_=cloth_.find_nearest(Vector(G[r,j]),.03)
                    if b is not None:
                        h=(Vector(G[r,j])-b).dot(n)
                        if h<of and h>-.02: G[r,j]+=np.array(n)*(of-h)
        if tips is not None:                                                                    # a collar with lapels: its front is laid as the tailor draws it, between four lines: the fold, the way over the gorge seam to the corner of the notch and from there to the tip, the straight outer rim from the tip up to the shoulder, and behind that the collar as it fell
            jn=int(np.searchsorted(g2-g2[0],reach)); t_=np.linspace(0,1,nf+1)[:,None]
            for side,(I_,Z_) in zip((1,-1),tips):
                J=np.arange(jn,-1,-1) if side>0 else np.arange(m-1-jn,m); k=8 if side>0 else -8; A=G[r0-1:,J].copy(); c0,d0,A0,F0=A[0],A[:,0],A[-1,0],A[0,-1]; I_,Z_=np.array(I_,float),np.array(Z_,float); l1,l2=np.linalg.norm(I_-F0),np.linalg.norm(Z_-I_); n1=int(np.clip(round(nf*l1/(l1+l2)),3,nf-3)); d1=np.concatenate([F0+(I_-F0)*np.linspace(0,1,n1+1)[:,None],I_+(Z_-I_)*np.linspace(0,1,nf-n1+1)[1:,None]])
                sl=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c0,axis=0),axis=1))]; sl/=sl[-1]; D_=np.linalg.norm(Z_-A0); ta=un(A0-G[-1,J[0]+k])*D_*.8; tb=un(Z_-A0)*D_; x=sl[:,None]; c1=(2*x**3-3*x**2+1)*A0+(x**3-2*x**2+x)*ta+(3*x**2-2*x**3)*Z_+(x**3-x**2)*tb
                Q=(1-t_)[:,None]*c0[None]+t_[:,None]*c1[None]+(1-x)[None]*d0[:,None]+x[None]*d1[:,None]-((1-t_)[:,None]*(1-x)[None]*c0[0]+(1-t_)[:,None]*x[None]*F0+t_[:,None]*(1-x)[None]*A0+t_[:,None]*x[None]*Z_)
                pull=ss(.10,.55,sl)[None]*ss(.02,.30,t_[:,0])[:,None]
                for turn in range(2):                                                           # over the cloth and over the lapel: lifted by a soft tent, never by a step
                    B_=np.zeros_like(Q); N_=np.zeros_like(Q); top=np.zeros(Q.shape[:2])
                    for i_ in np.ndindex(top.shape):
                        b,n,_,_=s.tree.find_nearest(Vector(Q[i_]),.06)
                        if b is None: B_[i_]=Q[i_]; N_[i_]=o[J[i_[1]]]; continue
                        h_=cloth_.ray_cast(b+n*.030,-n,.045); B_[i_]=b; N_[i_]=n; top[i_]=0. if h_[0] is None else max(0.,(h_[0]-b).dot(n))
                    N_=un(gaussian_filter(N_,(1,1,0),mode='nearest')); h=((Q-B_)*N_).sum(-1); need=top+of-h; w=np.maximum(need,0); w[0]=0; w[:,0]=0
                    for _ in range(14): e_=np.pad(w,1,mode='edge'); w=np.maximum(w,.25*(e_[:-2,1:-1]+e_[2:,1:-1]+e_[1:-1,:-2]+e_[1:-1,2:])); w[0]=0; w[:,0]=0
                    low=np.where(need<0,need*pull,0.); low=gaussian_filter(low,1.,mode='nearest')*(w<1e-6); Q=Q+N_*(w+low)[...,None]
                    if turn==0: q_=Q.copy(); q_[1:-1,1:-1]=.5*Q[1:-1,1:-1]+.125*(Q[:-2,1:-1]+Q[2:,1:-1]+Q[1:-1,:-2]+Q[1:-1,2:]); Q=q_
                G[r0-1:,J]=Q; lf[J]=np.linalg.norm(np.diff(Q,axis=0),axis=-1).sum(0)
            for q in range(1,nf+1): V_[r0-1+q]=.0085+lf*q/nf
        U=np.repeat(g2[None],len(G),0); de=np.minimum(np.repeat(end[None],len(G),0),V_[-1][None]-V_); de[:2]=.3
        s.slab(G,U,V_,np.repeat(W[None],len(G),0),s.t*1.1,mat,de,up=np.where(np.arange(len(G))[:,None,None]>4,o[None],0.)); q=[[i*m+j,i*m+j+1,(i+1)*m+j+1,(i+1)*m+j] for i in range(len(G)-1) for j in range(m-1)]; N=normals(G.reshape(-1,3),q); q=q if (N*np.repeat(o[None],len(G),0).reshape(-1,3)).sum()>0 else [x[::-1] for x in q]; s.neckwear=(G.reshape(-1,3),q); return G
    def build(s,name,mats,C,bind,names,slot):
        """everything becomes one object: threads, seams, layout for pictures, weights"""
        P=s.P; n=np.r_[0,np.cumsum([len(q['V']) for q in P])]; V=np.concatenate([q['V'] for q in P]); F=[[int(v)+int(n[i]) for v in f] for i,q in enumerate(P) for f in q['F']]; UV=np.concatenate([q['UV'] for q in P]); part=np.concatenate([q['part'] for q in P]); under=np.concatenate([q['under'] for q in P]); mat=np.concatenate([q['mat'] for q in P]); W=np.concatenate([q['W'] for q in P]); fn=np.array([len(f) for f in F]); own=np.repeat(np.arange(len(F)),fn); me=bpy.data.meshes.new(name); me.from_pydata(V.tolist(),[],F); me.polygons.foreach_set('use_smooth',np.ones(len(F),bool)); me.polygons.foreach_set('material_index',mat.astype(np.int32)); [me.materials.append(m) for m in mats]
        box=[]; pk=np.zeros_like(UV); ps=[q for q in np.unique(part) if q>=0]; B={}
        for q in ps: k=(part==q)[own]&(under[own]==0); B[q]=(UV[k].min(0)-.004,UV[k].max(0)+.004)
        order=sorted(ps,key=lambda q:-(B[q][1]-B[q][0])[1]); area=sum(np.prod(B[q][1]-B[q][0]) for q in ps); best=None
        for S in max(np.sqrt(area),max(float((q[1]-q[0]).max()) for q in B.values())/1.02 if len(B) else 0.)*np.linspace(1.02,2.6,70):
            x=y=h=0.; ok=True; pos={}
            for q in order:
                w,hh=B[q][1]-B[q][0]
                if x+w>S: x=0.; y+=h; h=0.
                if w>S or y+hh>S: ok=False; break
                pos[q]=(x,y); x+=w; h=max(h,hh)
            if ok: best=(S,pos); break
        S_,pos=best
        for q in ps: k=(part==q)[own]; pk[k]=(UV[k]-B[q][0]+np.array(pos[q]))/S_
        pk[:,0]+=under[own]; pk[(part<0)[own]]=.0005; me.uv_layers.new(name='pack').data.foreach_set('uv',pk.astype(np.float32).ravel()); me.attributes.new('cloth','FLOAT_VECTOR','CORNER').data.foreach_set('vector',np.concatenate([UV,part[own][:,None]],1).astype(np.float32).ravel())
        for k in LINES: v=np.concatenate([q['at'][k] for q in P]); me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',v.astype(np.float32))
        me.update(); o=bpy.data.objects.new(name,me); C.objects.link(o); bind(o,W,names); o['slot']=slot; o['pack_metres']=float(S_); print(f'   sewn {name}: {len(V)} points, {len(F)} faces, layout {S_:.2f} m square, pockets missed the cloth by at most {s.flat.far*1000:.1f} mm',flush=True); return o
def fabric_mat(name,stuff,col,wash=.25,stitch=None,dirt=0.,crease=1.,rib=0.,rib_hem=0.,rib_front=0.,lines=(('hem',.018),),seams=('side','armhole','shoulder','inner','middle','front'),melange=0.,hemw=.02,band='neck',ink=None,pattern=None,rough=None,run=0.,low='hem'):
    """cloth as it is worn: threads, washed out places, seams that pull the cloth together, rows of stitches. rib: width of a ribbed band at the neck; lines: rows of stitches (distance from which edge, metres); stitch: colour of the thread"""
    m,t=material(name); P=OBJ(t); at=t('Attribute'); at.attribute_name='cloth'; sx=t('SeparateXYZ',{0:at.outputs['Vector']}); U,V=sx.outputs[0],sx.outputs[1]; A=lambda n:ATT(t,n); mt=t.math; mul=lambda *a,**k:mt('MULTIPLY',*a,**k); add=lambda *a,**k:mt('ADD',*a,**k); bell=lambda x,c,w:mt('EXPONENT',mul(-1.,mt('POWER',mt('DIVIDE',mt('SUBTRACT',x,c),w),2.))); sn=lambda x,p:mt('SINE',mul(x,6.28319/p)); jit=mul(mt('SUBTRACT',noise(t,P,420.,2.),.5),.0007); u,v=add(U,jit),add(V,jit)
    n0,n1,n2,n3=noise(t,P,9.,4.,.6),noise(t,P,34.,4.,.6),noise(t,P,950.,2.,.6),noise(t,P,150.,3.,.6); fuzz={'knit':.5,'fleece':.7,'wool':.35}.get(stuff,0.)
    if stuff in('twill','denim','suiting'): p=dict(twill=.00125,denim=.00115,suiting=.0008)[stuff]; w=sn(add(u,mul(v,1.15)),p); wh=mul(w,.055)
    elif stuff=='jersey': w=mt('MULTIPLY',sn(u,.0011),add(.7,mul(sn(v,.0009),.3))); wh=mul(w,.035)
    elif stuff=='corduroy': w=sn(u,.0032); wh=mul(w,.35)
    elif stuff=='knit': w=mul(sn(u,.0044),add(.6,mul(sn(v,.0034),.4))); wh=mul(w,.35)
    elif stuff=='fleece': w=mt('SUBTRACT',mul(n3,2.),1.); wh=mul(w,.45)
    else: p=dict(linen=.00105,poplin=.0006,canvas=.0013).get(stuff,.0009); w=mul(sn(u,p),sn(v,p)); wh=mul(w,dict(linen=.055,canvas=.07).get(stuff,.02))
    tv=m.node_tree.nodes.new('ShaderNodeValue'); per=dict(twill=.00125,denim=.00115,suiting=.0008,jersey=.0010,corduroy=.0032,knit=.0039,fleece=.0067,linen=.00105,poplin=.0006,canvas=.0013).get(stuff,.0009); tv.name='threads'; tv['period']=per; m['fuzz']=.35+.5*fuzz; tv.outputs[0].default_value=1.; wh=mul(wh,tv.outputs[0])        # a picture too coarse for the threads must not show them: they would turn into dark blotches (figure_dump.py turns this number down)
    if stuff=='linen': sl=noise(t,t('CombineXYZ',{0:mul(U,1400.),1:mul(V,22.)}),1.,3.,.6); s2=noise(t,t('CombineXYZ',{0:mul(U,22.),1:mul(V,1400.)}),1.,3.,.6); slub=mt('SUBTRACT',mt('MAXIMUM',sl,s2),.5); wh=add(wh,mul(mul(slub,.22),tv.outputs[0]))
    c0=(*col,1); hi=tuple(min(1.,x*(1+.55*wash)+.10*wash) for x in col); lo=tuple(x*(1-.42*wash) for x in col); c=t.mix(t.ramp(n0,[(.30,0),(.70,1)]),lo,tuple(x*(1+.18*wash) for x in col)); c=t.mix(mul(t.ramp(n1,[(.35,0),(.7,1)]),.35),c,c0); c=t.mix(1,c,t.ramp(n2,[(.30,(.86,)*3),(.70,(1.13,)*3)]),'MULTIPLY')
    if stuff=='denim': st=noise(t,t('CombineXYZ',{0:mul(U,1700.),1:mul(V,60.)}),1.,3.,.6); k_=tv.outputs[0]; weft=[min(1.,x*2.2+q+.30*wash) for x,q in zip(col,(.045,.050,.058))]; c=t.mix(mul(add(mul(t.ramp(st,[(.42,0),(.72,1)]),k_),mul(mt('SUBTRACT',1.,k_),.38)),.42),c,tuple(weft))          # the white yarn below the blue one: single threads only in a picture that is fine enough for them, else their mean

    if stuff=='linen': c=t.mix(mul(t.ramp(slub,[(.05,0),(.28,1)]),.30),c,hi); 
    if melange: k_=tv.outputs[0]; c=t.mix(mul(add(mul(t.ramp(noise(t,t('CombineXYZ',{0:mul(U,900.),1:mul(V,160.)}),1.,3.,.6),[(.42,0),(.62,1)]),k_),mul(mt('SUBTRACT',1.,k_),.45)),melange),c,tuple(x*.42 for x in col))
    if pattern:                                                                          # dyed yarn: (repeat across, repeat along, share, colour) ...
        for pu,pv,sh,cl in pattern:
            for q,p in((u,pu),(v,pv)):
                if p: c=t.mix(mul(mt('LESS_THAN',mt('FRACT',mt('DIVIDE',add(q,10.),p)),sh),.55 if(pu and pv) else .85),c,(*cl,1))
    ridge=t('TexNoise',{'Vector':t('Mapping',{0:P,3:(8.,8.,4.2)}),'Scale':1.,'Detail':2.,'Distortion':1.2}).outputs[0]; r1=mt('POWER',mt('SUBTRACT',1.,mt('ABSOLUTE',mul(mt('SUBTRACT',ridge,.5),3.4),clamp=True),clamp=True),2.4); rg2=t('TexNoise',{'Vector':t('Mapping',{0:P,3:(21.,21.,11.),2:(.3,.2,.5)}),'Scale':1.,'Detail':3.,'Distortion':1.6}).outputs[0]; r2=mt('POWER',mt('SUBTRACT',1.,mt('ABSOLUTE',mul(mt('SUBTRACT',rg2,.5),4.2),clamp=True),clamp=True),2.); H=add(add(wh,mul(r1,.55*crease)),mul(r2,.22*crease)); H=add(H,mul(n1,.30*crease))
    fine=mt('MULTIPLY',noise(t,t('CombineXYZ',{0:mul(U,190.),1:mul(V,190.)}),1.,2.,.6),1.); along=add(U,V); dash=t.ramp(mt('PINGPONG',mt('DIVIDE',along,.0031),.5),[(.10,0),(.20,1)]); wear=0.; ST=None
    for s_ in seams: d=A(s_); a=mt('ABSOLUTE',d); H=add(H,mul(bell(d,0.,.0009),-.75)); H=add(H,mul(bell(a,.0036,.0030),mul(add(.35,fine),.42))); wear=add(wear,bell(a,.0032,.0024))
    for s_,q,*o_ in lines: on_=lambda: A(s_) if o_ else mt('ABSOLUTE',A(s_)); b=bell(on_(),q,.00042); H=add(H,mul(mul(b,dash),.30)); H=add(H,mul(bell(on_(),q,.0021),-.22)); ST=b if ST is None else mt('MAXIMUM',ST,b)
    pd=A('patch'); wear=add(wear,mt('LESS_THAN',pd,.0022)); 
    hd=A('hem'); wear=add(wear,bell(hd,0.,.0030)); 
    if rib and not run: nk=A(band); k=mt('LESS_THAN',nk,rib); H=t.mix(k,H,add(.75,mul(sn(U,.0021),.28))); H=add(H,mul(bell(nk,rib,.0010),-.9))
    if rib and run:                                                                      # a knitted band: its ribs stand across the edge, all around
        r_=m.node_tree.nodes.new('ShaderNodeValue'); r_.name='threads'; r_['period']=run; r_.outputs[0].default_value=1.; nk=A(band); k=mt('LESS_THAN',nk,rib); H=t.mix(k,H,add(.55,mul(mul(sn(A('run'),run),.62),r_.outputs[0]))); H=add(H,mul(bell(nk,rib,.0014),-.8))
    for b_,r_ in((low,rib_hem),('front',rib_front)):
        if r_: nk=mt('ABSOLUTE',A(b_)); k=mt('LESS_THAN',nk,r_); H=t.mix(k,H,add(.55,mul(sn(U if b_!='front' else V,.0052),.62))); H=add(H,mul(bell(nk,r_,.0014),-.8))
    c=t.mix(mul(mul(wear,t.ramp(n3,[(.35,.2),(.65,1)])),min(1.,wash*1.5),clamp=True),c,(*hi,1))
    if ST is not None: sc=stitch or tuple(min(1.,x*1.35+.02) for x in col); c=t.mix(mul(mul(ST,dash),.9,clamp=True),c,(*sc,1))
    if dirt: dm=mul(t.ramp(noise(t,P,6.5,6.,.68),[(.46,0),(.72,1)]),dirt); low=t('MapRange',{0:t('SeparateXYZ',{0:P}).outputs[2],1:.55,2:.05,3:.35,4:1.}).outputs[0]; c=t.mix(mul(dm,low),c,(.115,.092,.068,1))
    c=t.mix(mul(A('inside'),.35),c,tuple(x*.55 for x in col)); nrm=t('Bump',{'Height':H,'Strength':1.,'Distance':.001}); kw={'Base Color':c,'Roughness':rough or .86,'Specular IOR Level':.22,'Sheen Weight':.10+.35*fuzz+(.08 if stuff=='jersey' else 0),'Sheen Roughness':.5,'Normal':nrm}; t.surf(t('BsdfPrincipled',kw)); return m
def button_mats(col): return [plain('button_%02x%02x%02x'%tuple(int(c*255) for c in col),col,.28,coat=.4,var=.12,scale=300.),plain('button_hole',(.02,.018,.016),.9)]
def zip_mat(col=(.045,.045,.05)):
    """tape and coil of a nylon zip, dark: bright metal teeth of 3 mm are finer than the pictures of the clothes and turned into a row of blurred black and white blocks"""
    m,t=material('zip'); at=t('Attribute'); at.attribute_name='cloth'; sx=t('SeparateXYZ',{0:at.outputs['Vector']}); w=t.ramp(t.math('PINGPONG',t.math('DIVIDE',sx.outputs[1],.0030),.5),[(.18,0),(.28,1)]); k=t.math('GREATER_THAN',sx.outputs[0],.0023); c=t.mix(k,(*col,1),t.mix(w,(.026,.026,.029),(.040,.040,.044))); t.surf(t('BsdfPrincipled',{'Base Color':c,'Metallic':0.,'Roughness':t.mix(k,.8,.42),'Normal':t('Bump',{'Height':t.math('MULTIPLY',k,w),'Strength':.6,'Distance':.0006})})); return m

# ---- the garments. every function takes env (the person, filled by gp.py) and settings; it gives back the finished object and the sheet the next garment lies on ----
def twice(cut,*a,**k):
    """hangs a piece with coarse meshes first and then with fine ones, for the small folds; fine=0: only once"""
    p=cut(*a,**{**k,'level':1}); return p if not k.get('fine',14) else cut(*a,**{**k,'level':2,'start':p})
def ready(env,p,s,name,mats,off):
    env['p'].__dict__.setdefault('pieces',{})[name]=(p,s)
    o=s.build(f"{env['who']}_{name}",mats,env['C'],env['bind'],env['F'].names,env['slot']); o['bound']=1; V=[];F=[];n=0
    for q in s.P[:1]: F+=[[int(i)+n for i in x] for x,u in zip(q['F'],q['under']) if not u]; V.append(q['V']); n+=len(q['V'])                    # the next layer slides over the plain cloth, not over loops and pockets: it would hang on them in points
    A=[];B=[];n=0
    for q in s.P: B+=[[int(i)+n for i in x] for x,u in zip(q['F'],q['under']) if not u]; A.append(q['V']); n+=len(q['V'])                    # everything on it, for what is laid over the finished garment (braces, tie, apron)
    return o,dict(V=np.concatenate(V),F=F,off=off,edge=p.X[p.b],name=name,full=(np.concatenate(A),B))
def tee(env,col=(.50,.50,.49),wash=.2,melange=.35,rib=.018,pattern=None,ink=None,**kw):
    """T-shirt. rib: height of the ribbed band at the neck"""
    p=twice(upper,env['F'],env['form'],env['cols'],env['layers'],**{**dict(stuff='jersey',neck=(.014,.080),nape=-.010,wide=.020,ease=(.12,.14,.10),arm=(.10,.11,.11),longer=(.0,.022)),**kw}); Sewn.along(p,'band',.0030,lambda c: c[:,2].max()>env['F'].zs-.10 and abs(c[:,0].mean())<.05,lambda c: c[:,1].argmax()); s=Sewn(p,p.X); s.thick(); m=fabric_mat(f"tee_{env['who']}",'jersey',col,wash,rib=rib,band='band',run=.0030,lines=(('hem',.017),('hem',.0215),('shoulder',.004)),seams=('side','armhole','shoulder'),melange=melange,pattern=pattern,crease=.7); return ready(env,p,s,'tee',[m],.0036)
def shirt(env,col=(.62,.59,.53),stuff='linen',wash=.25,melange=0.,button=(.60,.55,.46),every=.082,pocket=0,collar=True,rolled=True,pattern=None,stitch=None,tuck=False,**kw):
    """shirt or blouse. every: distance of the buttons, pocket: 0 none, 1 on the left, 2 on both sides; rolled: sleeves rolled up; tuck: worn inside the trousers, ends a hand below their edge"""
    F=env['F']; k={**dict(yoke=(.036,-.004),stuff=stuff,neck=(.026,.086),nape=.002,side=.007,slit=.013 if env['female'] else -.013,buttons=.095,opening=(.086,0,0),ease=(.13,.14,.10),sleeve=1.36 if rolled else 1.985,arm=(.11,.10,.09),tailor=.25,cuff=.055 if rolled else .060,roll=.0034 if rolled else 0.,longer=(.045,.018),collar=collar,hem=.0,wide=.020),**(dict(hem=F.zh-F.zc+.036,ease=(.12,.11,.035),hemw=.003,longer=(.028,.010)) if tuck else {}),**kw}; p=twice(upper,F,env['form'],env['cols'],env['layers'],**k); s=Sewn(p,p.X); s.thick(.045)
    z=s.closed(); s.button_strip(); top=z; C_,N_,O_,W_,_,h_=s.top_front
    if collar: s.collar(stand=.031,fall=.043,path=(((.44 if k['buttons']>.04 else .66,-1.),.066 if env['female'] else .070),),open_=.22 if k['buttons']>.04 else .08,body=env['body'],lap=.026,back=.013 if k['buttons']>.04 else .0125); env['p'].__dict__.setdefault('neckwear',[]).append(s.neckwear)
    from placket import disc
    while z>F.zc+k['hem']+.075:                                                              # the buttons sit on the middle line of the strip
        j=int(np.abs(C_[:,2]-z).argmin()); V_,F_,H_,G_=disc(C_[j]-O_[j]*.0145+N_[j]*(h_+.0002),N_[j],C_[max(j-2,0)]-C_[min(j+2,len(C_)-1)],.0054,int(z*997)); s.add(V_,F_.tolist(),np.zeros((len(F_)*4,2)),-1,np.repeat(W_[j][None],len(V_),0),1); s.add(H_,G_.tolist(),np.zeros((len(G_)*4,2)),-1,np.repeat(W_[j][None],len(H_),0),2); z-=every
    for sg in((1,) if pocket==1 else (1,-1) if pocket else ()): s.patch(0,sg*.088,F.zs-.165,.105,.122,cut=.016,bulge=.0022,lift=0.)
    m=fabric_mat(f"shirt_{env['who']}",stuff,col,wash,stitch=stitch,lines=(('hem',.009),('front',.0032),('front',.031),('patch',.0022),('neck',.004),('shoulder',.0017,1)),seams=('side','armhole','shoulder','front'),melange=melange,pattern=pattern,crease=1.25 if stuff=='linen' else 1.); return ready(env,p,s,'shirt',[m,*button_mats(button)],.0064)
def necks(env):
    """collars of the clothes below, as trees"""
    return [BVHTree.FromPolygons(v.tolist(),f) for v,f in env['p'].__dict__.get('neckwear',[])]
def jacket(env,col=(.022,.045,.060),stuff='twill',wash=.35,dirt=.15,pockets=True,zip_=True,button=(.10,.10,.105),second=None,stitch=None,collar=(.028,.046,.058),**kw):
    """open work jacket. pockets: two with flaps on the chest, two below; collar: height of the stand, fall behind, length of the tips"""
    F=env['F']; k={**dict(yoke=(.044,-.016),stuff=stuff,neck=(.010,.084),nape=-.009,side=.011,sleeve=2.0,hem=.015,ease=(.20,.21,.16),hang=.011,taper=.10,calm=.75,arm=(.145,.12,.105),cuff=.052,cuffease=.102,tailor=.70,pad=(.85,.0035,0.),wide=.026,longer=(.010,.012),opening=(.074,.086,.096),over=.006,frames=45,collar=True),**kw}; p=twice(upper,F,env['form'],env['cols'],env['layers'],**k); s=Sewn(p,p.X); s.thick(.075); st,fa,ti=collar; s.collar(stand=st,fall=fa,path=(((.62,-1.),ti),),open_=.40,body=env['body'],over=necks(env)); zip_ and s.zip_()
    if pockets:
        for sg in(1,-1):
            s.patch(0,sg*.128,F.zs-.178,.122,.140,cut=.014,bulge=.004); s.patch(0,sg*.128,F.zs-.178+.070-.016,.131,.054,cut=.012,bulge=.0014,lift=.0035,on=.0040); s.button(0,sg*.128,F.zs-.178+.070-.016-.012,s.t*4.6+.0058,.0062,1,sg+3); v=F.zc+k['hem']+.036+.085; s.patch(0,sg*.140,v,.150,.165,cut=.0,bulge=.0055)
    m=fabric_mat(f"jacket_{env['who']}",stuff,col,wash,stitch=stitch,dirt=dirt,lines=(('hem',.030),('front',.0045),('front',.012),('patch',.0022),('patch',.0085),('armhole',.004),('shoulder',.0018,1),('shoulder',.0082,1)),seams=('side','armhole','shoulder','front'),crease=1.1); return ready(env,p,s,'jacket',[m,*button_mats(button),zip_mat()],.0045)
def pants(env,cut='work',col=(.030,.032,.036),stuff='twill',wash=.35,dirt=.0,second=None,button=(.12,.11,.10),stitch=None,loops=True,**kw):
    """trousers. cut: work (thigh pockets, knee patches), wide (wide legs, high waist), plain. second: colour of knee patches and flaps"""
    F=env['F']; pre=dict(work=dict(waist=.075,tilt=.028,legs=(.66,.50,.47),ease=(.012,.10),longer=.045,hem=.022),wide=dict(waist=.135,tilt=.018,legs=(.76,.80,.88),ease=(.008,.12),longer=.004,hem=.028),plain=dict(waist=.080,tilt=.026,legs=(.61,.47,.435),ease=(.010,.06),longer=.012))[cut]; k={**pre,'stuff':stuff,**kw}; p=twice(trousers,F,env['form'],env['cols'],env['layers'],env['ground'],**k); U,tp=p.at['side'],p.top; zz=p.V[:,2]; fr=(np.abs(p.th)<np.pi/2)&(zz>F.zc)
    a_,b_=np.array([-.072,.036]),np.array([-.004,.200]); d=(b_-a_)/np.linalg.norm(b_-a_); q=np.stack([U,tp],1)-a_; p.at['armhole']=only(fr&(tp<.205)&(tp>.034)&(U<.004)&(U>-.10),q[:,0]*d[1]-q[:,1]*d[0])                              # slanted openings of the front pockets
    xt=.036*np.sqrt(np.clip(1-(np.maximum(tp-.125,0)/.045)**2,0,1)); p.at['shoulder']=np.where(fr&(tp<.168)&(tp>.036)&(p.V[:,0]>.002),p.V[:,0]-xt,.3)                                # stitches of the fly
    if cut=='wide': p.at['armhole']=only(fr&(tp<.19)&(tp>.034)&(np.abs(U)<.05),U)
    s=Sewn(p,p.X); s.thick(.045); qu=(F.hips+k['ease'][1])/4; b=np.nonzero(p.b&(tp<2e-3))[0]
    def top(dom,u): j=b[(p.V[b,0]>0)==(dom==0)]; return float(zz[j[np.abs(U[j]-u).argmin()]]-F.zh)
    rk=k['legs'][1]/4; v2=1 if second is None else 1; mt=4 if second else 0
    for dom in(0,1):
        if loops and not any(q_['kind']=='waist' for q_ in env['p'].D.get('wear',())): [s.patch(dom,u,top(dom,u)-.0215,.0125,.050,bulge=.0012,step=.005,on=s.t*.6) for u in(-qu*.56,qu*.42)]
        for w,h,u,v,c in(((.150,.158,qu*.56,-.036-.052-.079,.030),) if cut!='wide' else ()): s.patch(dom,u,top(dom,u)+v,w,h,cut=c,bulge=.0026)
        if cut=='work': v=-F.thigh*.60; s.patch(dom,.006,v,.172,.190,cut=.018,bulge=.0085); s.patch(dom,.006,v+.095-.022,.182,.066,cut=.016,bulge=.0016,lift=.004,on=.0060,mat=mt); s.button(dom,-.050,v+.095-.040,.0128,.0060,1,dom); s.button(dom,.062,v+.095-.040,.0128,.0060,1,dom+5); s.patch(dom,-rk,-F.thigh+.015,.185,.250,cut=.020,bulge=.0016,on=.0018,mat=mt)
    belt_=any(q_['kind']=='waist' for q_ in env['p'].D.get('wear',())); belt_ or s.button(0,-qu+.006,top(0,-qu+.02)-.019,s.t*3.4,.0078,1,9); base=dict(stuff=stuff,wash=wash,stitch=stitch,dirt=dirt,lines=(('hem',.020),('top',.0035),('top',.037),('shoulder',.0),('patch',.0024),('patch',.0088),('armhole',.004)),seams=('side','inner','middle','armhole')); m=[fabric_mat(f"pants_{env['who']}",col=col,**base),*button_mats(button)]; m+=[zip_mat(),fabric_mat(f"pants2_{env['who']}",col=second,**base)] if second else []; return ready(env,p,s,'pants',m,.0052)
