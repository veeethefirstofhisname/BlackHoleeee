"""what Blender itself calculates: takes random small faces from the real models of one library and writes down everything a material sees there and gives back.
blender -b -P truth.py -- library"""
import sys; sys.dont_write_bytecode=True; T='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/'; sys.path.insert(0,T+'tool')
import bpy,json,time,os,numpy as np,hl_gen,mathutils
lib=sys.argv[sys.argv.index('--')+1]; t0=time.time(); rng=np.random.default_rng(3); L,_=hl_gen.build([lib]); G={}                       # material -> builder, number in it
for g in L:
    for k,(l,m,gr) in enumerate(g.m): G[m]=(g,k,gr)
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; S.render.engine='CYCLES'; S.cycles.device='CPU'; S.cycles.samples=1; S.render.threads_mode='FIXED'; S.render.threads=int(os.environ.get('T','1'))
I=json.load(open(T+'raw/'+lib+'/index.json')); place={}
for c,key,M,inst,par,rid,hid in I['places']: place.setdefault(key,M)
have={}; todo=[]                                                                    # which faces of which model
for key,meta in sorted(I['meshes'].items(),key=lambda x:(('|' in x[0]),x[0])):
    if not meta: continue
    want=[i for i,m in enumerate(meta['mats']) if m in G and have.get(m,0)<4]
    if want: todo.append((key,meta,want)); [have.__setitem__(meta['mats'][i],have.get(meta['mats'][i],0)+1) for i in want]
names={m for _,meta,w in todo for m in meta['mats'] if m}; onames=[k.split('|')[0] for k,_,_ in todo]
with bpy.data.libraries.load('/tmp/claude-0/s/952884577171/scratchpad/b3d/lib/'+lib+'.blend',link=False) as (src,dst): dst.materials=[m for m in src.materials if m in names]; dst.objects=[o for o in src.objects if o in set(onames)]
obs=[]; count={}
for key,meta,want in todo:
    z=np.load(T+'raw/'+lib+'/'+meta['file']); tm=z['tm']; pick=[]
    for i in want:
        f=np.nonzero(tm==i)[0]
        if len(f): pick.append(rng.choice(f,min(30,len(f)),replace=False)); count[meta['mats'][i]]=count.get(meta['mats'][i],0)+len(pick[-1])
    if not pick: continue
    f=np.concatenate(pick); lo=z['t'][f].reshape(-1); v=z['v'][z['lv'][lo]]; n=len(v); me=bpy.data.meshes.new('t'); me.from_pydata([],[],[]); me.vertices.add(n); me.loops.add(n); me.polygons.add(n//3)
    me.vertices.foreach_set('co',v.reshape(-1).astype(np.float32)); me.loops.foreach_set('vertex_index',np.arange(n,dtype=np.int32)); me.polygons.foreach_set('loop_start',np.arange(0,n,3,dtype=np.int32)); [me.materials.append(bpy.data.materials.get(m) if m else None) for m in meta['mats']]
    me.polygons.foreach_set('material_index',tm[f].astype(np.int32)); src_=bpy.data.objects[key.split('|')[0]]; act=src_.data.uv_layers.active.name if src_.type=='MESH' and src_.data.uv_layers.active else None; rend=next((u.name for u in src_.data.uv_layers if u.active_render),None) if src_.type=='MESH' else None
    me.update(calc_edges=True)
    for j,(an,dom,ty) in enumerate(meta['layers']):
        a=z['a_%d'%j]; a=a[z['lv'][lo]] if dom=='POINT' else a[lo] if dom=='CORNER' else None
        if a is None: continue                                                       # one value per face: comes with the next lines
        if ty=='FLOAT2': u=me.uv_layers.new(name=an); u.uv.foreach_set('vector',a.reshape(-1).astype(np.float32)); continue
        x=me.attributes.new(an,ty,'CORNER'); x.data.foreach_set({'FLOAT':'value','INT':'value','BOOLEAN':'value','INT8':'value','FLOAT_VECTOR':'vector'}.get(ty,'color'),a.reshape(-1))
    for u in me.uv_layers: u.active_render=u.name==(rend or act or u.name)
    nn=z['n'][lo].astype(np.float32)/32767; nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-9); me.normals_split_custom_set(nn.tolist())
    o=bpy.data.objects.new('T_'+key,me); S.collection.objects.link(o); M=place[key]; o.matrix_world=mathutils.Matrix((M[0:4],M[4:8],M[8:12],(0,0,0,1))); o.color=src_.color; ca=me.color_attributes.new('BAKE','FLOAT_COLOR','CORNER'); me.color_attributes.active_color=ca; me.color_attributes.render_color_index=me.color_attributes.find('BAKE'); obs.append((o,key))
print('faces',sum(len(o.data.polygons) for o,_ in obs),'models',len(obs),'materials',len(count),round(time.time()-t0,1),'s',flush=True)
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o,_ in obs]; bpy.context.view_layer.objects.active=obs[0][0]
mats=sorted(count); keep={}
for m in mats:
    nt=bpy.data.materials[m].node_tree; o=next((n for n in nt.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output),None) or next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'); e=nt.nodes.new('ShaderNodeEmission'); a=nt.nodes.new('ShaderNodeMath'); a.operation='ADD'; a.inputs[1].default_value=0; keep[m]=(nt,o,e,a)
    for k in('Displacement',):
        for l in list(o.inputs[k].links): nt.links.remove(l)
    for l in list(o.inputs['Surface'].links): nt.links.remove(l)
    nt.links.new(e.outputs[0],o.inputs['Surface'])
def bake(wire):
    """wire(material name, tree) gives the socket to look at and its kind, or nothing"""
    for m in mats:
        nt,o,e,a=keep[m]; r=wire(m,nt)
        for s in(e.inputs[0],a.inputs[0]):
            for l in list(s.links): nt.links.remove(l)
        e.inputs[1].default_value=1
        if r is None: e.inputs[0].default_value=(0,0,0,1); continue
        if r[1]=='F': nt.links.new(r[0],a.inputs[0]); nt.links.new(a.outputs[0],e.inputs[0])
        else: nt.links.new(r[0],e.inputs[0])
    bpy.ops.object.bake(type='EMIT',target='VERTEX_COLORS'); out={}
    for o,key in obs:
        x=np.zeros(len(o.data.loops)*4,np.float32); o.data.color_attributes['BAKE'].data.foreach_get('color',x); out[key]=x.reshape(-1,4)[:,:3]
    return out
helper={}
def node(m,nt,t,**kw):
    k=(m,t,str(kw))
    if k not in helper: n=nt.nodes.new(t); [setattr(n,a,b) for a,b in kw.items()]; helper[k]=n
    return helper[k]
see={}
for name,t,sock in(('P','ShaderNodeTexCoord','Object'),('N','ShaderNodeTexCoord','Normal'),('UV','ShaderNodeTexCoord','UV'),('PW','ShaderNodeNewGeometry','Position'),('NW','ShaderNodeNewGeometry','Normal'),('RND','ShaderNodeObjectInfo','Random'),('OCOL','ShaderNodeObjectInfo','Color')):
    if any(name in G[m][0].geo or name in('P','N') for m in mats): see[name]=bake(lambda m,nt:(node(m,nt,t).outputs[sock],'C'))
an=sorted({(a,k) for m in mats for a,ks in G[m][0].attr.items() for k in ks})
for a,k in an: see['at_%s|%s'%(a,k)]=bake(lambda m,nt:(node(m,nt,'ShaderNodeAttribute',attribute_name=a).outputs['Fac' if k=='F' else 'Vector'],k) if a in G[m][0].attr else None)
print('inputs',len(see),round(time.time()-t0,1),'s',flush=True)
np_=max(len(G[m][0].probes) for m in mats); res=[]; miss=set()
def look(j):
    def w(m,nt):
        g,k,gr=G[m]
        if j>=len(g.probes): return None
        i,key,ty,_=g.probes[j]; n=gr.nodes[i]
        if len(n['path'])>1: miss.add((m,j)); return None
        s=next(x for x in nt.nodes[n['name']].inputs if x.identifier==key)
        if not s.is_linked: miss.add((m,j)); return None
        return s.links[0].from_socket,ty
    return w
for j in range(np_): res.append(bake(look(j)))
out={}; meta=[]
for o,key in obs:
    mi=np.repeat(np.array([p.material_index for p in o.data.polygons]),3)
    for i in np.unique(mi):
        m=o.data.materials[i].name if o.data.materials[i] else None
        if m not in G: continue
        q=mi==i; pre='%04d_'%len(meta); g,k,gr=G[m]; meta.append(dict(mat=m,build=g.name,member=k,model=key,n=int(q.sum()),miss=[j for j in range(len(g.probes)) if (m,j) in miss]))
        for a,b in see.items(): out[pre+a]=b[key][q]
        for j in range(len(g.probes)): out[pre+'R%d'%j]=res[j][key][q]
os.makedirs(T+'truth',exist_ok=True); np.savez_compressed(T+'truth/'+lib+'.npz',meta=json.dumps(meta),**out); print('TRUTH',lib,'materials',len(mats),'probes',np_,'left out',len(miss),round(time.time()-t0,1),'s',flush=True)
