"""takes a garment of a seated passenger out for the cloth run (sitfolds.py) and puts the folds back in.
blender -b -t 1 -P py/sitio.py -- out p09 polo [level=0 from=lib/pp]    |    -- in p09 [to=lib/pp_new]
level: how often the mesh is split before (the finer person waits in lib/pp_fold)"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from even import *
from drape import finer
from scipy.spatial import cKDTree; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
a=[q for q in args() if '=' not in q]; kv=dict(q.split('=') for q in args() if '=' in q); how,name=a[:2]; W_=ROOT+'lib/pp_fold/'; GC=ROOT+'geo/cloth/'; os.makedirs(W_,exist_ok=True); reset()
src=ROOT+kv.get('from','lib/pp')+f'/{name}.blend' if how=='out' else W_+f'{name}.blend'
with bpy.data.libraries.load(src,link=False) as (s,d): d.collections=[c for c in s.collections if c in(name,name+'f')]
CS=[c for c in d.collections if c]; C=next(c for c in CS if c.name==name); [bpy.context.scene.collection.children.link(c) for c in CS]
body=next(o for o in C.objects if o.type=='MESH' and any(m and m.name.startswith('underlayer') for m in o.data.materials)); shoes=lambda o:'shoes' in o.name
worn=[o for o in C.objects if o.type=='MESH' and o is not body and o.vertex_groups and 'cloth' in o.data.attributes or (o.type=='MESH' and any(q in o.name for q in('pants','skirt')))]
P=np.load(GC+f'pose_{name}.npz'); bn=[str(q) for q in P['bn']]; ix={n:i for i,n in enumerate(bn)}
def weights(o):
    g=[ix.get(q.name,-1) for q in o.vertex_groups]; W=np.zeros((len(o.data.vertices),len(bn)),np.float32)
    for q in o.data.vertices:
        for k in q.groups:
            if g[k.group]>=0: W[q.index,g[k.group]]+=k.weight
    s=W.sum(1); bad=s<1e-4; W/=np.maximum(s,1e-6)[:,None]; I=np.argsort(-W,1)[:,:6]; Q=np.take_along_axis(W,I,1); Q/=np.maximum(Q.sum(1,keepdims=True),1e-6); return I.astype(np.int16),Q.astype(np.float32),int(bad.sum())
def normals(o): x=np.empty(len(o.data.vertices)*3,np.float32); o.data.update(); o.data.vertices.foreach_get('normal',x); return x.reshape(-1,3)
if how=='out':
    o=next(q for q in C.objects if q.type=='MESH' and a[2] in q.name and q.vertex_groups); lv=int(kv.get('level',0))
    if lv: m=finer(o,lv); ms=list(o.data.materials); o.data=m; m.materials.clear(); [m.materials.append(x) for x in ms]; m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),bool)); m.update()
    me=o.data; me.calc_loop_triangles(); t=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('vertices',t); q=np.full((len(me.polygons),4),-1,np.int32)
    for i,p in enumerate(me.polygons): k=p.vertices[:]; q[i,:len(k)]=k[:4]
    I,Q,b=weights(o); r=dict(v=cov(o),n=normals(o),t=t.reshape(-1,3),q=q,i=I,w=Q,obj=o.name); print('OUT',name,o.name,'points',len(I),'without bones',b,flush=True)
    ov,on,oi,ow,ok=[],[],[],[],[]
    for k,z in enumerate([body]+[z for z in worn if z is not o]):
        if shoes(z): continue
        I,Q,b=weights(z) if z.vertex_groups else (np.zeros((len(z.data.vertices),6),np.int16),np.zeros((len(z.data.vertices),6),np.float32),0); print('   beside it',z.name,len(I),'without bones',b); ov.append(cov(z)); on.append(normals(z)); oi.append(I); ow.append(Q); ok.append(np.full(len(I),k,np.int8))
    r.update(ov=np.concatenate(ov).astype(np.float32),on=np.concatenate(on),oi=np.concatenate(oi),ow=np.concatenate(ow),ok=np.concatenate(ok)); np.savez(GC+f's_{name}.npz',**r); bpy.data.libraries.write(W_+f'{name}.new.blend',set(CS),fake_user=True); os.replace(W_+f'{name}.new.blend',W_+f'{name}.blend')
else:
    r=np.load(GC+f's_{name}{kv.get("tag","")}_done.npz'); o=next(q for q in C.objects if q.name==str(r['obj'])); y,x=r['y'].astype(float),r['x'].astype(float); assert len(o.data.vertices)==len(x) and np.abs(cov(o)-y).max()<1e-4,'not the same garment'
    B0=BVHTree.FromPolygons(y.tolist(),[p.vertices[:] for p in o.data.polygons]); o.data.vertices.foreach_set('co',x.ravel().astype(np.float32)); o.data.update(); B1=BVHTree.FromPolygons(x.tolist(),[p.vertices[:] for p in o.data.polygons]); bv=cov(body); bnn=normals(body); bad=[]
    def over(T,q):                                                                      # how far a point of the skin stands in front of the cloth (inside: negative)
        l,u,f,e=T.find_nearest(Vector(q),.05); return -9. if l is None else (Vector(q)-l).dot(u) if abs((Vector(q)-l).dot(u))>.7*e else -9.
    for i in range(len(bv)):
        b=over(B1,bv[i])
        if .0003<b<.012 and B1.find_nearest(Vector(bv[i]),.05)[1].dot(Vector(bnn[i]))>.2 and over(B0,bv[i])<.0003: bad.append((b,i))
    print('   skin that comes through the cloth now:',len(bad),'points, at most mm',round(max([b for b,_ in bad]+[0])*1000,1),'at',[tuple(bv[i].round(2).tolist()) for b,i in sorted(bad)[::-1][:6]]); d=x-y; T=cKDTree(y); print('IN',name,o.name,'moved mm',np.percentile(np.linalg.norm(d,axis=1)*1000,[50,90,99,100]).round(1))
    # button strip, pocket: they go with the cloth under them and stay on top of it; buttons and their holes ride on the strip, turned with it
    def move(v,k=6): e,j=T.query(v,k=k); w=1/(e+.0015)**2; w/=w.sum(1,keepdims=True); return (d[j]*w[...,None]).sum(1)
    def above(tree,p): l,u,f,e=tree.find_nearest(Vector(p),.04); return (9.,None) if l is None else (float((Vector(p)-l).dot(u)),np.array(u))
    strips=[]; ride=[z for z in C.objects if z.type=='MESH' and z.name.startswith(o.name+'_')]
    for z in sorted(ride,key=lambda z:z.name.endswith(('_buttons','_holes'))):
        v=cov(z); E=edges(z.data); n=len(v); L=connected_components(coo_matrix((np.ones(len(E)),E.T),shape=(n,)*2),directed=False)[1]; m=move(v)
        if not z.name.endswith(('_buttons','_holes')):
            A=coo_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)).tocsr(); g=np.maximum(np.asarray(A.sum(1)),1)
            for _ in range(8): m=.5*m+.5*(A@m)/g
            for _ in range(4):
                need=np.zeros(n); N_=np.zeros((n,3))
                for i in range(n):
                    h,u=above(B1,v[i]+m[i])
                    if u is not None: h0=above(B0,v[i])[0]; need[i]=max(0.,max(min(h0,.004),.0009)-h); N_[i]=u
                q=need.copy()
                for _ in range(6): q=np.maximum(need,.5*q+.5*(A@q[:,None]/g)[:,0])
                N_=(A@N_)/g+N_; N_/=np.maximum(np.linalg.norm(N_,axis=1),1e-9)[:,None]; m+=N_*q[:,None]
            nn0=normals(z).astype(float); z.data.vertices.foreach_set('co',(v+m).ravel().astype(np.float32)); z.data.update(); strips.append((v,m,nn0,normals(z).astype(float))); print('   on the cloth',z.name,'mm',round(float(np.linalg.norm(m,axis=1).max()*1000),1),'lifted at last',round(float(q.max()*1000),2))
        else:
            for k in np.unique(L):
                I=L==k; c=v[I].mean(0); best=min(strips,key=lambda t:np.linalg.norm(t[0]-c,axis=1).min()) if strips else None
                if best is None or np.linalg.norm(best[0]-c,axis=1).min()>.02: m[I]=m[I].mean(0); continue
                j=np.argsort(np.linalg.norm(best[0]-c,axis=1))[:10]; a0=best[2][j].mean(0); a1=best[3][j].mean(0); R_=np.array(Vector(a0).rotation_difference(Vector(a1)).to_matrix()); m[I]=(v[I]-c)@R_.T+c+best[1][j].mean(0)-v[I]
            z.data.vertices.foreach_set('co',(v+m).ravel().astype(np.float32)); z.data.update(); print('   with it',z.name,len(np.unique(L)),'pieces, mm',round(float(np.linalg.norm(m,axis=1).max()*1000),1))
    nm,sh=kv.get('nm'),kv.get('sheen')                                                   # the folds are real now: painted ones in the relief map go, cotton does not shimmer
    for m in o.data.materials:
        for q in (m.node_tree.nodes if m and m.node_tree else []):
            if nm and q.type=='NORMAL_MAP': q.inputs['Strength'].default_value=float(nm)
            if sh and q.type=='BSDF_PRINCIPLED': q.inputs['Sheen Weight'].default_value=float(sh)
    if os.path.exists(GC+f'u_{name}.npz'):                                              # stripes set anew (threads.py)
        q=np.load(GC+f'u_{name}.npz'); a_=o.data.attributes['cloth']; c=np.empty(len(o.data.loops)*3,np.float32); a_.data.foreach_get('vector',c); c=c.reshape(-1,3); c[q['T'].ravel()]=q['c'].reshape(-1,3); a_.data.foreach_set('vector',c.ravel()); print('   stripes set anew')
    mi=np.empty(len(body.data.polygons),np.int32); body.data.polygons.foreach_get('material_index',mi); assert (mi==1).sum()>1500 and body.data.materials[1].name.startswith('underlayer'); s_=sticks_out(body,[z for z in worn if not shoes(z)]); print('body outside the clothes',s_); assert s_[0]<=12
    TO=ROOT+kv.get('to','lib/pp_new'); os.makedirs(TO,exist_ok=True); bpy.data.libraries.write(TO+f'/{name}.new.blend',set(CS),fake_user=True); os.replace(TO+f'/{name}.new.blend',TO+f'/{name}.blend'); print('SAVED',TO,name,flush=True)
sys.stdout.flush(); os._exit(0)
