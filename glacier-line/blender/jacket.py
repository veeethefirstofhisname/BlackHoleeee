"""the suit jacket of a finished person: the front lies plain, a clean welt pocket, round buttons in place of the crumpled ones.
blender -b -t 1 -P py/jacket.py -- person x,y,z,radius [x,y,z,radius ...] pocket=x,y,z,slope [out=folder]"""
import sys,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from even import *
from placket import disc,button_mat,plain
from scipy.sparse.csgraph import connected_components,dijkstra
import bmesh
def graph(v,e): L=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1); N=len(v); return S.coo_matrix((np.r_[L,L],(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(N,N)).tocsr()
def way(o,c,R,rounds=1):
    """like plain_patch, but measured along the cloth, so that the lapel and the front edge stay as they are"""
    me=o.data; v,n,e=cov(o),nor(o),edges(me); N=len(v); G=graph(v,e); i0=int(np.linalg.norm(v-c,axis=1).argmin()); d=dijkstra(G,indices=i0,limit=R*1.25); lp=np.empty(len(me.loops),np.int64); me.loops.foreach_get('edge_index',lp); op=np.zeros(N,bool); op[e[np.bincount(lp,minlength=len(e))<2].ravel()]=True; A=(G>0).astype(float).tocsr()
    for _ in range(2): op=op|(A@op>0)
    I=(d<R)&~op; L=lap(o); k,b=np.nonzero(I)[0],np.nonzero(~I)[0]; LI=L[:,k]; Q=(LI.T@LI).tocsc(); r=-(LI.T@(L[:,b]@v[b])); w=v.copy(); w[k]=np.stack([spsolve(Q,r[:,i]) for i in range(3)],1); h0=bump(v,e,n)[k]; me.vertices.foreach_set('co',w.ravel()); me.update(); print(f'   {len(k)} points around {v[i0].round(3)}, bumps {np.abs(h0).max():.1f} -> {np.abs(bump(w,e,nor(o))[k]).max():.1f} mm, moved up to {np.linalg.norm(w-v,axis=1).max()*1000:.1f} mm')
def islands(me):
    """which faces hang together in the texture"""
    uv=np.empty(len(me.loops)*2,np.float32); me.uv_layers[0].data.foreach_get('uv',uv); uv=uv.reshape(-1,2).round(5); E={}; nf=len(me.polygons)
    for p in me.polygons:
        L=list(p.loop_indices); V=list(p.vertices)
        for i in range(len(V)): j=(i+1)%len(V); x,y=sorted(((V[i],L[i]),(V[j],L[j]))); E.setdefault((x[0],y[0],*uv[x[1]],*uv[y[1]]),[]).append(p.index)
    P=np.array([(q[0],q[k]) for q in E.values() for k in range(1,len(q))]); return connected_components(S.coo_matrix((np.ones(len(P)),(P[:,0],P[:,1])),(nf,nf)),False)[1]
def unpocket(o,c,R=.09):
    """cuts the crumpled pocket out and closes the front with one piece of cloth; returns the place and the direction of the old opening in the texture"""
    from mathutils.geometry import delaunay_2d_cdt
    me=o.data; l=islands(me); s=np.bincount(l); ce=np.array([list(p.center) for p in me.polygons]); fn=np.array([list(p.normal) for p in me.polygons]); z=(np.linalg.norm(ce-c,axis=1)<R); big=max(set(l[z&(fn[:,1]<-.3)]),key=lambda i:s[i]); small=[i for i in set(l[z]) if s[i]<500 and z[l==i].all()]; print('   front is piece',big,'with',s[big],'faces; pocket pieces',[(int(i),int(s[i])) for i in small])
    bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); ul=bm.loops.layers.uv.active; cl=bm.loops.layers.float_vector.get('cloth'); main={f for f in bm.faces if l[f.index]==big}; bmesh.ops.delete(bm,geom=[f for f in bm.faces if l[f.index] in small],context='FACES'); be=[e for e in bm.edges if len(e.link_faces)==1 and e.link_faces[0] in main and (np.linalg.norm(np.array(e.verts[0].co)-c)<R)]; nb={}
    for e in be:
        for q in e.verts: nb.setdefault(q,[]).append(e.other_vert(q))
    out=[]; todo=set(nb)
    while todo:
        a=next(iter(todo)); L=[a]; last=None; ok=True
        while True:
            w=[q for q in nb[L[-1]] if q is not last] if len(nb[L[-1]])==2 else []
            if not w: ok=False; break
            last=L[-1]
            if w[0] is a: break
            L.append(w[0])
        g=[a]; seen={a}
        while g: q=g.pop(); w=[x for x in nb[q] if x not in seen]; seen|=set(w); g+=w
        todo-=seen
        if ok and len(L)>5: out.append(L)
        elif len(seen)>5: print('   an opening that does not close',len(seen))
    print('   openings',[len(L) for L in out]); info=None; new=[]
    for L in out:
        g=lambda x:next(q for q in x.link_loops if q.face in main); U=np.array([g(x)[ul].uv[:] for x in L],float); X=np.array([x.co[:] for x in L]); K=np.array([g(x)[cl][:] for x in L]) if cl else None; NN=np.array([g(x).face.normal[:] for x in L]).mean(0); c0=X.mean(0); ax=np.linalg.svd(X-c0)[2]; W=(X-c0)@ax[:2].T; h=.0055; n=len(W); lo,hi=W.min(0),W.max(0); gx,gy=np.meshgrid(np.arange(lo[0]+h/2,hi[0],h),np.arange(lo[1]+h/2,hi[1],h)); G=np.c_[gx.ravel(),gy.ravel()]
        def inside(G):
            ins=np.zeros(len(G),bool); j=n-1
            for i in range(n): ins^=((W[i,1]>G[:,1])!=(W[j,1]>G[:,1]))&(G[:,0]<(W[j,0]-W[i,0])*(G[:,1]-W[i,1])/((W[j,1]-W[i,1]) or 1e-12)+W[i,0]); j=i
            return ins
        d=np.linalg.norm(G[:,None]-W[None],axis=2).min(1); G=G[inside(G)&(d>h*.55)]; dv=-(np.ptp(U[:,1])+.012); r=delaunay_2d_cdt([Vector(p) for p in np.r_[W,G]],[(i,(i+1)%n) for i in range(n)],[],0,1e-9); V2=np.array([p[:] for p in r[0]]); F2=[t for t in r[2] if inside(V2[list(t)].mean(0)[None])[0]]; src=r[3]; M=[]
        def f(p,A): w=1/(np.linalg.norm(W-p,axis=1)+1e-6)**2; return (A*w[:,None]).sum(0)/w.sum()
        for i,p in enumerate(V2): k=[q for q in src[i] if q<n]; M.append((L[k[0]],U[k[0]],K[k[0]] if cl else None) if k else (bm.verts.new(f(p,X)),f(p,U),f(p,K) if cl else None))
        made=0
        for t in F2:
            t=list(t); q=np.array([M[i][0].co[:] for i in t]); t=t if np.cross(q[1]-q[0],q[2]-q[0])@NN>0 else t[::-1]; vs=[M[i][0] for i in t]
            if len(set(vs))<3 or bm.faces.get(vs): continue
            w=bm.faces.new(vs); w.smooth=True; made+=1; new.append(w)
            for q,i in zip(w.loops,t):
                q[ul].uv=M[i][1]
                if cl: q[cl]=M[i][2]
        a=ax[0]; ln=np.ptp((X-c0)@a); m=U.mean(0); a2=np.linalg.svd(U-m)[2][0]; print('   opening of',n,'edges closed with',made,'of',len(F2),'faces,',round(ln*1000),'mm long'); info=(m,a2,ln,dv) if info is None or n>info[4] else info; info=info[:4]+(max(n,info[4]) if len(info)>4 else n,)
    left=sum(1 for e in be if e.is_valid and len(e.link_faces)==1); print('   edges still open',left)
    bm.normal_update(); bm.faces.index_update(); new=[f.index for f in new]; bm.to_mesh(me); bm.free(); me.update(); return info[:4]+(new,)
def front_of(o,new):
    """the faces of the piece that the new faces were sewn into, without lapel and collar"""
    l=islands(o.data); a=set(new); i=np.bincount(l[list(new)]).argmax(); return set(np.nonzero(l==i)[0].tolist())|a
def lower(o,dv,which=None):
    """takes the cloth from a little further down in the texture (the stripes run that way): where the opening was, nothing is painted"""
    me=o.data; uv=np.empty(len(me.loops)*2,np.float32); me.uv_layers[0].data.foreach_get('uv',uv); uv=uv.reshape(-1,2); k=np.concatenate([list(p.loop_indices) for p in me.polygons if which is None or p.index in which]); uv[k,1]+=dv; me.uv_layers[0].data.foreach_set('uv',uv.ravel()); print('   texture of',o.name,'taken',round(-dv,4),'lower, now',uv[k].min(0).round(3),uv[k].max(0).round(3))
def spot(o,m,a,step):
    """a place in the texture (and a second one, step further along a) -> the place on the front, and the direction there"""
    me=o.data; me.calc_loop_triangles(); uv=np.empty(len(me.loops)*2,np.float32); me.uv_layers[0].data.foreach_get('uv',uv); uv=uv.reshape(-1,2).astype(float); TL=np.array([t.loops[:] for t in me.loop_triangles]); TV=np.array([t.vertices[:] for t in me.loop_triangles]); v=cov(o); r=[]
    for p in(m,m+a*step):
        A,B,D=uv[TL[:,0]],uv[TL[:,1]],uv[TL[:,2]]; d=(B[:,0]-A[:,0])*(D[:,1]-A[:,1])-(B[:,1]-A[:,1])*(D[:,0]-A[:,0]); d=np.where(np.abs(d)<1e-14,1e-14,d); s_=((p[0]-A[:,0])*(D[:,1]-A[:,1])-(p[1]-A[:,1])*(D[:,0]-A[:,0]))/d; t_=((B[:,0]-A[:,0])*(p[1]-A[:,1])-(B[:,1]-A[:,1])*(p[0]-A[:,0]))/d; k=np.nonzero((s_>=-1e-6)&(t_>=-1e-6)&(s_+t_<=1+1e-6))[0][0]; r.append(v[TV[k]].T@np.array([1-s_[k]-t_[k],s_[k],t_[k]]))
    return r[0],r[1]-r[0]
def tree(o,which=None): me=o.data; me.calc_loop_triangles(); L=[x for x in me.loop_triangles if which is None or x.polygon_index in which]; t=[tuple(x.vertices) for x in L]; return BVHTree.FromPolygons([tuple(p) for p in cov(o)],t),[tuple(x.loops) for x in L],np.array(t)
def welt(o,c,way_,W=.100,H=.023,C=None,which=None):
    """a strip of the same cloth on the chest, the stripes run on"""
    T,TL,TV=tree(o,which); me=o.data; v=cov(o); l,u,_,_=T.find_nearest(Vector(c),.05); u=np.array(u); a=np.array(way_,float); a*=np.sign(a[0]); a-=u*(a@u); a/=np.linalg.norm(a); b=np.cross(u,a); b*=np.sign(b[2]); on=lambda x:all(T.ray_cast(Vector(np.array(l)+a*x+b*y+u*.03),Vector(-u))[0] is not None for y in(-H/2-.004,0,H/2+.004)); lo=next(q for q in np.arange(-W/2-.010,0,.001) if all(on(t) for t in np.arange(q,q+.03,.002))); mv=max(0,lo+.012+W/2); l=T.find_nearest(Vector(np.array(l)+a*mv),.05)[0]; print('   welt moved',round(mv*1000),'mm away from the lapel'); s=np.r_[-1,-.985,np.linspace(-.95,.95,41),.985,1]*W/2; t=np.r_[-1,-.92,np.linspace(-.8,.8,11),.93,1.]*H/2; X=np.zeros((len(t),len(s),3)); IT=np.zeros((len(t),len(s)),int); BC=np.zeros((len(t),len(s),3)); miss=0
    for i,y in enumerate(t):
        for j,x in enumerate(s):
            p=np.array(l)+a*x+b*(y+.0012*math.cos(x/W*3.1)); h,m,f,_=T.ray_cast(Vector(p+u*.03),Vector(-u)); h,m,f,_=(h,m,f,0) if h is not None and m.dot(Vector(u))>.2 else T.find_nearest(Vector(p),.08); miss+=(h-Vector(p)).dot(Vector(a))**2>1e-6; h=np.array(h); m=np.array(m); e=min((W/2-abs(x))/.0022,(y+H/2)/.0022,1.); top=(y/H+.5); X[i,j]=h+m*(.0012+.0011*math.sqrt(max(e,0))+.0010*top*max(e,0)); IT[i,j]=f; q=v[TV[f]]; w=np.linalg.lstsq(np.c_[np.r_[q.T,[[1,1,1]]]],np.r_[h,1],rcond=None)[0]; BC[i,j]=w
    r,k=X.shape[:2]; i,j=np.meshgrid(np.arange(r-1),np.arange(k-1),indexing='ij'); i,j=i.ravel(),j.ravel(); F=np.stack([i*k+j,i*k+j+1,(i+1)*k+j+1,(i+1)*k+j],1); P=X.reshape(-1,3); fn=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,3]]-P[F[:,0]]).sum(0); F=F if fn@u>0 else F[:,::-1]
    # the open upper edge has a thickness: a second row folded back into the pocket
    n0=len(P); edge=np.arange((r-1)*k,r*k); P=np.concatenate([P,P[edge]-u*.0016-b*.0010]); G=np.stack([edge[:-1],edge[1:],n0+np.arange(1,k),n0+np.arange(k-1)],1); fn=np.cross(P[G[:,1]]-P[G[:,0]],P[G[:,3]]-P[G[:,0]]).sum(0); G=G if fn@b>0 else G[:,::-1]; F=np.concatenate([F,G]); it=np.r_[IT.ravel(),IT[-1]]; bc=np.concatenate([BC.reshape(-1,3),BC[-1]])
    q=bpy.data.meshes.new('welt'); q.from_pydata(P.tolist(),[],F.tolist()); q.materials.append(me.materials[0]); q.polygons.foreach_set('use_smooth',np.ones(len(F),bool)); lv=F.ravel(); TL=np.array(TL)
    for uv in me.uv_layers: z=np.empty(len(me.loops)*2,np.float32); uv.data.foreach_get('uv',z); z=z.reshape(-1,2); q.uv_layers.new(name=uv.name).data.foreach_set('uv',(z[TL[it]]*bc[:,:,None]).sum(1)[lv].astype(np.float32).ravel())
    if 'cloth' in me.attributes: z=np.empty(len(me.loops)*3,np.float32); me.attributes['cloth'].data.foreach_get('vector',z); z=z.reshape(-1,3); q.attributes.new('cloth','FLOAT_VECTOR','CORNER').data.foreach_set('vector',(z[TL[it]]*bc[:,:,None]).sum(1)[lv].astype(np.float32).ravel())
    q.update(); w=bpy.data.objects.new(o.name+'_welt',q); C.objects.link(w); print('   welt pocket at',np.array(l).round(3),'points beside the panel',miss); return w
def rebutton(o,C,col=(.020,.017,.015)):
    """every loose button of the garment is taken away and a round one is put on the cloth in its place"""
    me=o.data; v,e=cov(o),edges(me); N=len(v); c,l=connected_components(S.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(N,N)),False); s=np.bincount(l); B=[k for k in range(c) if s[k]==249]; M=[v[l==k] for k in B]; bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[bm.verts[i] for i in np.nonzero(np.isin(l,B))[0]],context='VERTS'); bm.to_mesh(me); bm.free(); me.update()
    T,_,_=tree(o); BV=[];BF=[];HV=[];HF=[];kb=kh=0
    for m,q in enumerate(M):
        c=q.mean(0); a,u,_,_=T.find_nearest(Vector(c),.05); a,u=np.array(a),np.array(u); w=q-c; far=np.sort(np.linalg.norm(w,axis=1))[-20:].mean(); r=.0100 if far>.0085 else .0068; up=np.array([0,0,1.])-u*u[2]; up/=np.linalg.norm(up); f,ff,hv,hf=disc(a+u*.0016,u,up,r,m+7); BV.append(f); BF.append(ff+kb); HV.append(hv); HF.append(hf+kh); kb+=len(f); kh+=len(hv); print('   button',a.round(3),'radius mm',r*1000,'was',round(far*1000,1))
    if BV: mesh(o.name+'_buttons',np.concatenate(BV),np.concatenate(BF),mat=button_mat(col),coll=C); mesh(o.name+'_holes',np.concatenate(HV),np.concatenate(HF),mat=plain('button_hole',(.012,.011,.010),.9),coll=C)
if __name__=='__main__':
    a=[q for q in args() if '=' not in q]; kv=dict(q.split('=') for q in args() if '=' in q); name=a[0]; reset(); P=ROOT+f'lib/pp/{name}.blend'
    with bpy.data.libraries.load(P,link=False) as (s,d): d.collections=[name,name+'f']
    C,CF=d.collections; o=next(q for q in C.objects if q.type=='MESH' and 'suit' in q.name and '_welt' not in q.name); body=next(q for q in C.objects if q.name.startswith(name+'_skin_f')); print(name,o.name); was=set(C.objects)
    rebutton(o,C)
    hole=unpocket(o,np.array([float(t) for t in kv['pocket'].split(',')][:3])) if 'pocket' in kv else None
    for q in a[1:]: x=[float(t) for t in q.split(',')]; way(o,np.array(x[:3]),x[3])
    if hole: c_,d_=spot(o,hole[0],hole[1],.02); side=float(kv.get('side',0)); w_=welt(o,c_+d_/np.linalg.norm(d_)*np.sign(d_[0])*side,d_,W=float(kv.get('wide',.100)),C=C,which=front_of(o,hole[4])); lower(w_,hole[3]); lower(o,hole[3],set(hole[4]))
    for q in set(C.objects)-was: CF.objects.link(q)
    under(body,[o],[[float(t) for t in q.split(',')] for q in a[1:]]); r=sticks_out(body,[o]); print('   underlayer outside the clothes',r); assert r[0]<=12,'the body comes through the clothes'
    mi=np.empty(len(body.data.polygons),np.int32); body.data.polygons.foreach_get('material_index',mi); assert (mi==1).sum()>1500 and body.data.materials[1].name.startswith('underlayer'),'underlayer missing on '+name
    t=ROOT+kv.get('out','lib/pp')+f'/{name}.blend'; os.makedirs(os.path.dirname(t),exist_ok=True); bpy.data.libraries.write(t+'.new',{C,CF},fake_user=True); os.replace(t+'.new',t); print('SAVED',t,flush=True)
