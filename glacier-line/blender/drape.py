"""cloth simulation for the clothes of the people: every garment keeps the lengths it has on the standing figure and is laid on the posed one,
so spare fabric has to go somewhere and makes folds at elbows, waist, lap and knees. Inner layers first; buttons, belts and ties ride along."""
import bpy,time,os
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
# spare fabric, bending stiffness, mass, stretch stiffness
KIND=[(('fisherman_sweater',),(1.065,2.4,.42,14.)),(('suit_3','tie_and_jacket','female_suit'),(1.018,6.0,.45,30.)),(('t-shirt','polo'),(1.075,.22,.20,16.)),(('pants',),(1.050,1.1,.36,22.)),(('casualsuit','elegantsuit'),(1.072,.5,.24,17.))]
# people close to the camera: finer mesh, a little more spare fabric that bends more easily, more time to settle
FX,FB,FF=float(os.environ.get('FX',.015)),float(os.environ.get('FB',.30)),int(os.environ.get('FF',40))
def kind(k):
    for names,v in KIND:
        if any(q in k for q in names): return v
    return (1.03,1.,.3,18.)
def coords(me):
    me=getattr(me,'data',me); v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); return v.reshape(-1,3)
def simulate(P,F,R,pin,cols,S,frames=int(os.environ.get('DFRAMES',30)),quality=7,ties=()):
    sc=bpy.data.scenes.new('sim'); sc.frame_start=1; sc.frame_end=frames; sc.render.fps=24; ex,bend,mass,ten=S; c=R.mean(0); R=c+(R-c)*ex
    me=bpy.data.meshes.new('cl'); me.from_pydata(R.tolist(),list(ties),F); ob=bpy.data.objects.new('cl',me); sc.collection.objects.link(ob); ob.shape_key_add(name='Basis'); k=ob.shape_key_add(name='pose',from_mix=False); k.data.foreach_set('co',P.ravel().astype(np.float32)); k.value=1.
    g=ob.vertex_groups.new(name='pin'); [g.add([int(i)],float(w),'REPLACE') for i,w in zip(*pin)]; qs=[]
    for o in cols:
        q=bpy.data.objects.new('col',o.data); q.matrix_world=o.matrix_world; sc.collection.objects.link(q); q.modifiers.new('c','COLLISION'); q.collision.thickness_outer=.0015; q.collision.thickness_inner=.008; q.collision.cloth_friction=10.; q.collision.damping=.35; qs.append(q)
    m=ob.modifiers.new('cloth','CLOTH'); s=m.settings; s.quality=quality; s.mass=mass; s.air_damping=2.; s.tension_stiffness=ten; s.compression_stiffness=ten; s.shear_stiffness=ten*.4; s.bending_stiffness=bend; s.tension_damping=8.; s.compression_damping=8.; s.shear_damping=6.; s.bending_damping=.6; s.rest_shape_key=me.shape_keys.key_blocks['Basis']; s.vertex_group_mass='pin'; s.pin_stiffness=1.
    q=m.collision_settings; q.use_collision=True; q.collision_quality=3; q.distance_min=.0025; q.use_self_collision=False; m.point_cache.frame_start=1; m.point_cache.frame_end=frames
    for i in range(1,frames+1): sc.frame_set(i)
    e=ob.evaluated_get(sc.view_layers[0].depsgraph); w=e.to_mesh(); V=coords(w); e.to_mesh_clear()
    for q in qs: bpy.data.objects.remove(q,do_unlink=True)
    bpy.data.objects.remove(ob,do_unlink=True); bpy.data.meshes.remove(me); bpy.data.scenes.remove(sc); return V
def finer(o,level,co=None):
    """the object's mesh with every face split level times, smoothly; co: other positions for the same points"""
    sc=bpy.context.scene; me=o.data.copy()
    if co is not None: me.vertices.foreach_set('co',np.asarray(co,np.float32).ravel()); me.update()
    q=bpy.data.objects.new('fine',me); sc.collection.objects.link(q); m=q.modifiers.new('s','SUBSURF'); m.levels=m.render_levels=level; m.boundary_smooth='PRESERVE_CORNERS'; bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); r=bpy.data.meshes.new_from_object(q.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg); bpy.data.objects.remove(q,do_unlink=True); bpy.data.meshes.remove(me); return r
def densify(f,R0,goal=.0125,most=3):
    """split the garment until its points are about goal metres apart; returns the standing shape of the new points"""
    e=np.empty(len(f.data.edges)*2,np.int64); f.data.edges.foreach_get('vertices',e); e=e.reshape(-1,2); L=np.linalg.norm(R0[e[:,0]]-R0[e[:,1]],axis=1); L=np.sqrt((L**2).mean()); n=int(np.clip(round(np.log2(L/goal)),0,most))
    if n==0: return R0
    r=finer(f,n,R0); R=coords(r); bpy.data.meshes.remove(r); q=finer(f,n); mats=list(f.data.materials); old=f.data; f.data=q; q.materials.clear(); [q.materials.append(m) for m in mats]; bpy.data.meshes.remove(old); q.polygons.foreach_set('use_smooth',np.ones(len(q.polygons),bool)); q.update(); return R
def push(v,tree,off,reach=.12):
    from mathutils import Vector
    for i,p in enumerate(v):
        l,n,_,d=tree.find_nearest(Vector(p),reach)
        if l is None: continue
        q=(Vector(p)-l).dot(n)
        if q<off: v[i]=p+np.array(n)*(off-q)
    return v
def peaks(skin,zs,wd):
    """the two foremost points of the chest on the standing figure"""
    C=[]
    for s in(-1,1): b=skin[(s*skin[:,0]>.03)&(s*skin[:,0]<wd-.02)&(skin[:,2]<zs-.04)&(skin[:,2]>zs-.27)]; C.append(b[b[:,1].argmin()])
    return C
def calm(P,R,E,C,rad=.05,rounds=30,way=None):
    """no small bumps around the points C: fabric has a stiffness of its own. P: points to change, R: the same points on the standing figure"""
    w=np.zeros(len(P))
    for c in C: w=np.maximum(w,np.clip((rad-np.linalg.norm(R-c,axis=1))/(rad*.4),0,1))
    P=np.array(P,float); dg=np.maximum(np.bincount(E.ravel(),minlength=len(P)),1)[:,None]; w=w[:,None]*.6
    for _ in range(rounds):
        a=np.zeros_like(P); np.add.at(a,E[:,0],P[E[:,1]]); np.add.at(a,E[:,1],P[E[:,0]]); d=a/dg-P
        if way is not None: d=(d@way)[:,None]*way                               # only in depth: front edges and hems stay where they are
        P=P+d*w
    return P
def fabric(me,R,skin,S,E,W):
    """thread coordinates of a shirt in metres, across and along the cloth, taken from the standing figure and kept per face corner so that seams stay sharp.
    R: garment on the standing figure, S, E, W: left shoulder, elbow and wrist. third value: 1 on the upper garment, 0 on trousers"""
    n=len(R); e=edges_of(me); L=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(n,n)),directed=False)[1]; top=np.full(L.max()+1,-9.); np.maximum.at(top,L,R[:,2]); up=(top[L]>S[2]-.12)
    b=skin[(np.abs(skin[:,2]-(S[2]-.16))<.012)&(np.abs(skin[:,0])<S[0]-.01)]; yc=(b[:,1].min()+b[:,1].max())/2; th=np.arctan2(b[:,0],yc-b[:,1]); r=np.hypot(b[:,0],b[:,1]-yc); g=np.linspace(-np.pi,np.pi,181); o=np.argsort(th); rr=np.interp(g,th[o],r[o],period=2*np.pi); rr=np.convolve(np.r_[rr[-8:-1],rr,rr[1:8]],np.ones(9)/9,'same')[7:-7]; ds=np.sqrt(rr**2+np.gradient(rr,g)**2)*(g[1]-g[0]); arc=np.cumsum(ds); arc-=np.interp(0,g,arc); full=arc[-1]-arc[0]
    # over chest and shoulders the threads run straight up, seen from the front and from the back
    def flat(x,back):
        h=np.linspace(0,np.pi/2,90); t=np.pi-h if back else h; rt=np.interp(t,g,rr); xx=rt*np.sin(h); m=int(np.argmax(xx>.72*xx.max())); at=np.interp(t,g,arc); at=(full/2-at) if back else at; sl=(at[m]-at[m-3])/(xx[m]-xx[m-3]); ax=np.abs(x); u=np.where(ax<xx[m],np.interp(ax,xx[:m+1],at[:m+1]),at[m]+(ax-xx[m])*sl); return np.sign(x)*((full/2-u) if back else u)
    # the sleeve follows the arm around the elbow
    P=np.array([S-(E-S)*.4,E,W+(W-E)*.6])
    for _ in range(5): q0=P[:-1]*.75+P[1:]*.25; q1=P[:-1]*.25+P[1:]*.75; P=np.concatenate([P[:1],np.stack([q0,q1],1).reshape(-1,3),P[-1:]])
    l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; k=np.linspace(0,l[-1],260); P=np.stack([np.interp(k,l,P[:,i]) for i in range(3)],1); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); e1=np.empty_like(T); v=np.cross(T[0],[0,1.,0])
    for i in range(len(T)): v=v-T[i]*(v@T[i]); v/=np.linalg.norm(v); e1[i]=v
    e2=np.cross(T,e1); M=np.c_[np.abs(R[:,0]),R[:,1:]]; d,j=cKDTree(P).query(M); q=M-P[j]; arm=(np.abs(R[:,0])>S[0]-.002)&(d<.11); f2=np.arctan2((q*e2[j]).sum(1),(q*e1[j]).sum(1)); f1=np.arctan2(R[:,0],yc-R[:,1])
    lv=np.empty(len(me.loops),np.int64); me.loops.foreach_get('vertex_index',lv); ls=np.empty(len(me.polygons),np.int64); me.polygons.foreach_get('loop_start',ls); lt=np.empty(len(me.polygons),np.int64); me.polygons.foreach_get('loop_total',lt); fi=np.repeat(np.arange(len(ls)),lt); mean=lambda c:(np.add.reduceat(c[lv].astype(float),ls)/lt)[fi]; A=mean(arm)>.5; back=mean(R[:,1])>yc
    def unwrap(f): c=f[lv]; hi=np.maximum.reduceat(c,ls); lo=np.minimum.reduceat(c,ls); return c,(hi-lo>np.pi)[fi]&(c<0)
    c1,w1=unwrap(f1); c2,w2=unwrap(f2); x,z=R[lv,0],R[lv,2]; h=np.clip((z-(S[2]-.15))/.09,0,1); h=h*h*(3-2*h); ub=np.interp(c1,g,arc)+full*w1; bk=flat(x,True); bk=np.where(np.abs(bk-ub)>full/2,bk+np.sign(ub-bk)*full,bk); ut=np.where(back,bk,flat(x,False)); u=np.where(A,(c2+2*np.pi*w2)*.054,ub*(1-h)+ut*h); v=np.where(A,k[j][lv],z); X=np.stack([u,v,up[lv].astype(float)],1).astype(np.float32); q=me.attributes.get('cloth') or me.attributes.new('cloth','FLOAT_VECTOR','CORNER'); q.data.foreach_set('vector',X.ravel())
def buttons(R,be,zs,most=.034,under=.055):
    """pairs of points along the two front edges of a shirt that are held together by its buttons. be: border edges"""
    nb={}; [(nb.setdefault(int(i),[]).append(int(j)),nb.setdefault(int(j),[]).append(int(i))) for i,j in be]; seen=set(); out=[]
    for s0 in nb:
        if s0 in seen: continue
        path=[s0]; seen.add(s0)
        while True:
            q=[j for j in nb[path[-1]] if j not in seen]
            if not q: break
            path.append(q[0]); seen.add(q[0])
        p=np.array(path); x,y,z=R[p].T
        if np.ptp(z)<.25: continue
        ok=(np.abs(x)<.045)&(y<np.median(R[:,1]))&(z<zs-under)&(z>z.min()+.012)
        if not ok.any() or ok.all(): continue
        st=int(np.nonzero(~ok)[0][0]); p=np.roll(p,-st); ok=np.roll(ok,-st); runs=[]; c=[]
        for i,k in zip(p,ok):
            if k: c.append(i)
            elif c: runs.append(c); c=[]
        if c: runs.append(c)
        runs=sorted([r for r in runs if np.ptp(R[r][:,2])>.12],key=lambda r:-np.ptp(R[r][:,2]))[:2]
        if len(runs)<2: continue
        A,B=np.array(runs[0]),np.array(runs[1]); d,j=cKDTree(R[B]).query(R[A]); out+=[(int(a),int(B[k])) for a,k,q in zip(A,j,d) if q<most and a!=B[k]]
    return out
def edges_of(me): e=np.empty(len(me.edges)*2,np.int64); me.edges.foreach_get('vertices',e); return e.reshape(-1,2)
def bridge(R,skin,zs,wd,s=.92):
    """a blouse spans from one side of the chest to the other and falls straight from there, it does not follow every hollow.
    R: garment on the standing figure, skin: the body in it, zs: height of the shoulder joints, wd: half the width of the trunk. returns the way forward of every point"""
    from scipy.spatial import ConvexHull
    from scipy.ndimage import gaussian_filter,maximum_filter,distance_transform_edt,map_coordinates
    b=skin[(np.abs(skin[:,0])<wd-.03)&(skin[:,2]<zs-.04)&(skin[:,2]>zs-.27)]; a=b[b[:,1].argmin()]; za=a[2]; yc=(b[:,1].min()+b[:,1].max())/2; D=np.zeros(len(R)); k=np.nonzero((R[:,1]<yc)&(np.abs(R[:,0])<wd+.015)&(R[:,2]>za-.33)&(R[:,2]<zs+.03))[0]
    if len(k)<200: return D
    P=np.c_[R[k,0],R[k,2],-R[k,1]]; q=ConvexHull(P).equations; q=q[q[:,2]>1e-5]; st=.004; x0,z0=P[:,0].min(),P[:,1].min(); nx,nz=int(np.ptp(P[:,0])/st)+2,int(np.ptp(P[:,1])/st)+2; H=np.full((nz,nx),-9.); np.maximum.at(H,(((P[:,1]-z0)/st).round().astype(int),((P[:,0]-x0)/st).round().astype(int)),P[:,2]); i=distance_transform_edt(H<-8,return_distances=False,return_indices=True); H=gaussian_filter(maximum_filter(H[tuple(i)],3),1.2)
    X,Z=np.meshgrid(x0+st*np.arange(nx),z0+st*np.arange(nz)); E=np.min([-(n0*X+n1*Z+d)/n2 for n0,n1,n2,d in q],0); t=lambda a,b,x:(lambda u:u*u*(3-2*u))(np.clip((x-a)/(b-a),0,1)); w=t(wd+.005,wd-.045,np.abs(X))*t(zs+.005,zs-.045,Z)*t(za-.31,za-.17,Z); G=gaussian_filter(np.clip(E-H,0,.06)*w*s,2.2); D[k]=map_coordinates(G,[(P[:,1]-z0)/st,(P[:,0]-x0)/st],order=1,mode='nearest'); print(f'   spans the chest: up to {D.max()*1000:.0f} mm',flush=True); return D
def tree_of(P,F):
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromPolygons(P.tolist(),F)
def settle(V,E,layers,rounds=4,border=None,bend=.0045):
    """the fabric stays outside of every layer below it, without spikes. layers: tree, distance"""
    n=len(V); dg=np.maximum(np.bincount(E.ravel(),minlength=n),1)[:,None]
    for r in range(rounds):
        W=V.copy()
        for tree,off in layers: W=push(W,tree,off)
        near=np.linalg.norm(W-V,axis=1)>.0004; V=W
        if r==rounds-1 or not near.any(): break
        for _ in range(3): q=near.copy(); q[E[near[E[:,0]],1]]=True; q[E[near[E[:,1]],0]]=True; near=q
        for _ in range(2): a=np.zeros((n,3)); np.add.at(a,E[:,0],V[E[:,1]]); np.add.at(a,E[:,1],V[E[:,0]]); V=np.where(near[:,None],V+(a/dg-V)*.5,V)
    b=np.zeros(n,bool) if border is None else border
    for _ in range(8):                                                                # no sharp corners: fabric bends in a radius
        a=np.zeros((n,3)); np.add.at(a,E[:,0],V[E[:,1]]); np.add.at(a,E[:,1],V[E[:,0]]); d=a/dg-V; bad=(np.linalg.norm(d,axis=1)>bend)&~b
        if not bad.any(): break
        V=V+d*(.6*bad)[:,None]
    return V
def hems(V,R,be,rounds=14):
    """an edge that is straight on the standing figure gets no teeth on the posed one. be: border edges, R: the same points standing"""
    nb={}; [(nb.setdefault(int(i),[]).append(int(j)),nb.setdefault(int(j),[]).append(int(i))) for i,j in be]; k=np.array([i for i,q in nb.items() if len(q)==2]); 
    if len(k)<8: return V,0
    n=np.array([nb[i] for i in k]); turn=lambda P:(lambda a,b:-(a*b).sum(1)/np.maximum(np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1),1e-9))(P[n[:,0]]-P[k],P[n[:,1]]-P[k]); cr,cp=turn(R),turn(V); bad=np.zeros(len(V),bool); bad[k]=(cr>.90)&(cr-cp>.14); m0=int(bad.sum()); ok=np.zeros(len(V),bool); ok[k]=cr>.80
    for _ in range(4): q=bad.copy(); q[k]|=bad[n[:,0]]|bad[n[:,1]]; bad=q&ok
    w=bad[k][:,None]*.5; V=V.copy()
    for _ in range(rounds): V[k]+=w*((V[n[:,0]]+V[n[:,1]])/2-V[k])
    return V,m0
def drape(f,R0,cols,k,body,zs=None,fine=0.):
    """f: garment as laid on the posed body, R0: the same points on the standing figure, cols: what lies underneath"""
    t=time.time(); me=f.data; P=coords(me); n=len(P)
    if len(R0)!=n: print('   no drape, points differ',k,len(R0),n); return False
    e=np.empty(len(me.edges)*2,np.int64); me.edges.foreach_get('vertices',e); e=e.reshape(-1,2); L=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(n,n)),directed=False)[1]
    lp=np.empty(len(me.loops),np.int64); me.loops.foreach_get('edge_index',lp); bd=np.zeros(n,bool); be=e[np.bincount(lp,minlength=len(e))<2]; bd[be.ravel()]=True
    size=np.bincount(L); big=[c for c in range(len(size)) if size[c]>.06*n and np.ptp(R0[L==c],0).max()>.32 and np.sort(np.ptp(R0[L==c],0))[1]>.16]; B=cKDTree(coords(body)); far={c:B.query(P[L==c][::5])[0].mean() for c in big}; H=R0[:,2].max(); foot=0. if R0[:,2].min()>-.05 else R0[:,2].min()
    low=lambda c:R0[L==c][:,2].max()<foot+1.18*(.9 if H<1.45 else 1.); order=sorted(big,key=lambda c:(not low(c),far[c])); out=P.copy(); done=[]; S=kind(k); S=(S[0]+FX,S[1]*FB,S[2],S[3]) if fine else S; tmp=[]; drape.ties=[]; LAY=[(tree_of(coords(q),[tuple(p.vertices) for p in q.data.polygons]),.0018 if q is body else .0035) for q in cols]
    for c in order:
        ix=np.nonzero(L==c)[0]; re=np.full(n,-1); re[ix]=np.arange(len(ix)); F=[[int(re[v]) for v in p.vertices] for p in me.polygons if L[p.vertices[0]]==c]; r=R0[ix]; top=r[:,2].max(); b=bd[ix]
        # what holds it: the waistband, or the collar
        if low(c): w=np.clip((r[:,2]-(top-.045))/.03,0,1)
        else: w=np.where(np.abs(r[:,0])<.14,np.clip((r[:,2]-(top-.19))/.10,0,1),0.); w=np.maximum(w,np.where((np.abs(r[:,0])<.045)&(P[ix][:,1]<np.median(P[ix][:,1])),np.clip((r[:,2]-(top-.30))/.10,0,1),0.)*.9)         # collar and button band keep their shape
        ax=np.abs(r[:,0])
        if not low(c) and ax.max()>.44: q_=b&(ax>ax.max()-.10); d_=cKDTree(r[q_]).query(r)[0]; w=np.maximum(w,np.where(ax>.30,np.clip((.085-d_)/.045,0,1),0.)*.97)         # so do the cuffs of long sleeves
        pin=(np.nonzero(w>0)[0],w[w>0]); tie=[] if low(c) else buttons(r,[(re[i],re[j]) for i,j in be if L[i]==c],zs or r[:,2].max()-.08,under=.0 if 'casualsuit' in k else .055); V=simulate(P[ix],F,r,pin,cols+tmp,S if not(low(c) and 'suit' in k) else (1.03,1.6,.4,22.),ties=tie,**(dict(frames=FF,quality=8) if fine else {})); drape.ties+=[(int(ix[i]),int(ix[j])) for i,j in tie]; T_=np.array(tie).reshape(-1,2); gp=lambda Q:(np.linalg.norm(Q[T_[:,0]]-Q[T_[:,1]],axis=1)*1000) if len(T_) else np.zeros(1); gs=[gp(Q) for Q in(r,P[ix],V)]; d=np.linalg.norm(V-P[ix],axis=1); ok=np.isfinite(V).all() and np.percentile(d,99)<(.17 if low(c) and 'suit' in k else .11) and d.max()<.30
        print(f'   draped {k} part {c}: {len(ix)} points, {len(tie)} button points apart {'/'.join(f'{q.max():.0f}' for q in gs)} mm, moved median {np.median(d)*1000:.0f} mm, 99% {np.percentile(d,99)*1000:.0f} mm, max {d.max()*1000:.0f} mm, {"ok" if ok else "NOT USED"} {time.time()-t:.0f}s',flush=True)
        ed=re[e[(L[e[:,0]]==c)]]; q_=settle(V if ok else P[ix],ed,LAY,border=b,bend=.0045*(fine/.0125 if fine else 1.)); q_,m0=hems(q_,r,re[be[L[be[:,0]]==c]]); print('      teeth in the hems',m0); out[ix]=q_ if not m0 else settle(q_,ed,LAY,rounds=2,border=b,bend=.0045*(fine/.0125 if fine else 1.)); LAY.append((tree_of(out[ix],F),.0035))
        m2=bpy.data.meshes.new('done'); m2.from_pydata(out[ix].tolist(),[],F); o2=bpy.data.objects.new('done',m2); tmp.append(o2); done.append(ix)
    if done:
        a=np.concatenate(done); rest=np.setdiff1d(np.arange(n),a)
        if len(rest): dd,ii=cKDTree(P[a]).query(P[rest],k=6); w=1/(dd+1e-4); out[rest]+=((out[a]-P[a])[ii]*w[...,None]).sum(1)/w.sum(1)[:,None]
        me.vertices.foreach_set('co',out.ravel()); me.update()
    for o in tmp: m=o.data; bpy.data.objects.remove(o,do_unlink=True); bpy.data.meshes.remove(m)
    return True
