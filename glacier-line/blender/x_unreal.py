"""one library collection -> one GLB for Unreal. Colours of the procedural materials are baked into the vertices.
args: library.blend collection out.glb max_triangles [skip=name,name] [keep=name,name] [scale=1]"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
import bmesh
a=args(); lib_,cn,out,mx=a[0],a[1],a[2],int(a[3]); kv=dict(x.split('=') for x in a[4:]); skip=[s for s in kv.get('skip','').split(',') if s]; keep=[s for s in kv.get('keep','').split(',') if s]
reset(); s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=1; s.render.threads_mode='FIXED'; s.render.threads=int(kv.get('threads',4)); t0=time.time()
with bpy.data.libraries.load(ROOT+lib_ if not lib_.startswith('/') else lib_,link=False) as (src,dst): dst.collections=[cn]
C=dst.collections[0]; s.collection.children.link(C)
GROUP=(('glass',('glass','pane','lens','window')),('metal',('chrome','steel','galv','rail','tyre','brass','copper','spring','collector','wire')),('glow',('led','bulb','glow','lamp_on')),('leaf',('leaf','grass','needle','spruce','broadleaf','petal','fg_','fern','bush')),('water',('water','foam','stream','fall','lake')))
def group(n):
    n=n.lower()
    for g,w in GROUP:
        if any(k in n for k in w): return g
    return 'solid'
def principled(nt):
    """first real surface behind the output"""
    o=next((n for n in nt.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output),None) or next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'); st=[l.from_node for l in o.inputs[0].links]; seen=set(); em=None
    while st:
        n=st.pop(0)
        if n in seen: continue
        seen.add(n)
        if n.type=='BSDF_PRINCIPLED': return n,o
        if n.type in('EMISSION','BSDF_DIFFUSE','BSDF_GLOSSY','BSDF_TRANSLUCENT') and em is None: em=n
        st+=[l.from_node for i in n.inputs for l in i.links if l.from_socket.type=='SHADER']
    return em,o
def flat(m):
    """shows nothing but the base colour, for the bake; returns look values for the simple material"""
    nt=m.node_tree; p,o=principled(nt); v=dict(group=group(m.name),rough=.6,metal=0.)
    if p is None: src,col=None,(.5,.5,.5,1)
    else:
        i=p.inputs.get('Base Color') or p.inputs.get('Color'); src=i.links[0].from_socket if i.links else None; col=tuple(i.default_value)
        for k,q in(('Roughness','rough'),('Metallic','metal')):
            j=p.inputs.get(k)
            if j is not None and not j.links: v[q]=float(j.default_value)
            elif j is not None and k=='Metallic': v[q]=.6
    e=nt.nodes.new('ShaderNodeEmission'); e.inputs[1].default_value=1.
    if src: nt.links.new(src,e.inputs[0])
    else: e.inputs[0].default_value=col
    nt.links.new(e.outputs[0],o.inputs[0]); return v
# real meshes from everything in the collection
dg=bpy.context.evaluated_depsgraph_get(); parts=[]; names=set(o.name for o in C.all_objects)
for q in dg.object_instances:
    o=q.object; root=(q.parent.original.name if q.is_instance and q.parent else o.original.name)
    if o.type not in('MESH','CURVE') or root not in names or any(k in o.name or k in root for k in skip) or (keep and not any(k in o.name for k in keep)): continue
    me=bpy.data.meshes.new_from_object(o.original if False else o,preserve_all_data_layers=True,depsgraph=dg)
    if me is None or not len(me.polygons): continue
    for i,sl in enumerate(o.original.material_slots):                                    # paints that belong to the object and not to its mesh
        if sl.link=='OBJECT' and sl.material and i<len(me.materials): me.materials[i]=bpy.data.materials[sl.material.name]
    me.transform(q.matrix_world)
    if q.matrix_world.determinant()<0: me.flip_normals()
    parts.append((o.name,me))
for o in list(C.all_objects): o.hide_render=True; o.hide_set(True)
tot=sum(sum(max(p.loop_total-2,1) for p in me.polygons) if len(me.polygons)<3e5 else int(len(me.loops)-2*len(me.polygons)) for _,me in parts); print('parts',len(parts),'triangles',tot,round(time.time()-t0,1),flush=True)
obs=[]
for n,me in parts: o=bpy.data.objects.new('x_'+n,me); s.collection.objects.link(o); obs.append(o)
bpy.ops.object.select_all(action='DESELECT')
for o in obs: o.select_set(True)
bpy.context.view_layer.objects.active=obs[0]
if len(obs)>1: bpy.ops.object.join()
o=bpy.context.view_layer.objects.active; o.name=o.data.name=os.path.basename(out)[:-4]
if 'leaves' in kv:                                                                   # fewer but larger leaves: leaves=<part kept>:<scale>:<materials>
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    fr,sc,ws=kv['leaves'].split(':'); ws=ws.split(','); me=o.data; ids=[i for i,m in enumerate(me.materials) if m and any(w in m.name for w in ws)]; mi_=np.zeros(len(me.polygons),np.int32); me.polygons.foreach_get('material_index',mi_); lf=np.isin(mi_,ids); lt=np.zeros(len(me.polygons),np.int32); me.polygons.foreach_get('loop_total',lt); lv=np.zeros(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',lv); fo=np.repeat(np.arange(len(lt)),lt); st_=np.r_[0,np.cumsum(lt)[:-1]]; k=lf[fo]; n=len(me.vertices)
    c_=connected_components(coo_matrix((np.ones(k.sum()),(lv[k],lv[st_[fo[k]]])),shape=(n,n)),directed=False)[1]; g_=np.random.default_rng(4); pick_=g_.random(c_.max()+1)<float(fr); co=np.zeros(n*3,np.float32); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); u=np.zeros(n,bool); u[lv[k]]=True; w=np.bincount(c_[u],minlength=c_.max()+1); ce=np.stack([np.bincount(c_[u],co[u,j],minlength=c_.max()+1)/np.maximum(w,1) for j in range(3)],1); co[u]=ce[c_[u]]+(co[u]-ce[c_[u]])*float(sc); me.vertices.foreach_set('co',co.ravel())
    bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); dead=lf&~pick_[c_[lv[st_]]]; bmesh.ops.delete(bm,geom=[bm.faces[int(i)] for i in np.nonzero(dead)[0]],context='FACES'); bm.to_mesh(me); bm.free(); tot=sum(max(p.loop_total-2,1) for p in me.polygons); print('leaves',int(pick_[np.unique(c_[u])].sum()),'of',len(np.unique(c_[u])),'triangles',tot)
if 'thin' in kv:                                                                     # fewer triangles in some materials only: thin=<part>:<materials>
    ra,ws=kv['thin'].split(':'); ws=ws.split(','); ids={i for i,m in enumerate(o.data.materials) if m and any(w in m.name for w in ws)}; q=o.copy(); q.data=o.data.copy(); s.collection.objects.link(q)
    for ob_,inside in((o,False),(q,True)): bm=bmesh.new(); bm.from_mesh(ob_.data); bmesh.ops.delete(bm,geom=[f for f in bm.faces if (f.material_index in ids)!=inside],context='FACES'); bm.to_mesh(ob_.data); bm.free()
    bpy.ops.object.select_all(action='DESELECT'); q.select_set(True); bpy.context.view_layer.objects.active=q; d=q.modifiers.new('d','DECIMATE'); d.ratio=float(ra); d.use_collapse_triangulate=True; bpy.ops.object.modifier_apply(modifier='d'); o.select_set(True); bpy.context.view_layer.objects.active=o; bpy.ops.object.join(); tot=sum(max(p.loop_total-2,1) for p in o.data.polygons); print('thinned to',tot)
if tot>mx: d=o.modifiers.new('d','DECIMATE'); d.ratio=mx/tot; d.use_collapse_triangulate=True; bpy.ops.object.modifier_apply(modifier='d')
if 'fine' in kv:                                                                     # big plain walls need more corners to carry their colours: fine=<largest edge in metres>:<materials>
    lim,ws=kv['fine'].split(':'); lim=float(lim); ws=ws.split(','); bm=bmesh.new(); bm.from_mesh(o.data); ids={i for i,m in enumerate(o.data.materials) if m and any(w in m.name for w in ws)}
    for _ in range(7):
        ed=[e for e in bm.edges if e.calc_length()>lim and any(f.material_index in ids for f in e.link_faces)]
        if not ed: break
        bmesh.ops.subdivide_edges(bm,edges=ed,cuts=1,use_grid_fill=True)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4]); bm.to_mesh(o.data); bm.free(); print('finer',len(o.data.polygons))
bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.split_edges(bm,edges=[e for e in bm.edges if len({f.material_index for f in e.link_faces})>1]); bm.to_mesh(o.data); bm.free()      # colours must not run into each other
me=o.data; look={}
for i,m in enumerate(me.materials):
    if m and m.name not in look: look[m.name]=flat(m)
ca=me.color_attributes.new('Col','BYTE_COLOR','CORNER'); me.color_attributes.active_color=ca; me.color_attributes.render_color_index=me.color_attributes.find('Col'); b=s.render.bake; b.target='VERTEX_COLORS'; b.use_selected_to_active=False; b.margin=0
bpy.ops.object.bake(type='EMIT',target='VERTEX_COLORS'); print('baked',len(me.polygons),round(time.time()-t0,1),flush=True)
# few simple materials, named by what Unreal has to do with them
new={}; slot=[]
for m in me.materials:
    v=look.get(m.name,dict(group='solid',rough=.6,metal=0.)) if m else dict(group='solid',rough=.6,metal=0.); r=round(min(max(v['rough'],.05),1)*5)/5; k=f"GL_{v['group']}_{int(r*10):02d}"; 
    if k not in new:
        q=bpy.data.materials.new(k); q.use_nodes=True; p=q.node_tree.nodes['Principled BSDF']; c=q.node_tree.nodes.new('ShaderNodeVertexColor'); c.layer_name='Col'; q.node_tree.links.new(c.outputs[0],p.inputs['Base Color']); p.inputs['Roughness'].default_value=max(r,.05); p.inputs['Metallic'].default_value={'metal':.85}.get(v['group'],0.)
        if v['group']=='glass': p.inputs['Alpha'].default_value=.25; q.surface_render_method='BLENDED'
        new[k]=q
    slot.append(k)
ix=np.zeros(len(me.polygons),np.int32); me.polygons.foreach_get('material_index',ix); ks=list(new); remap=np.array([ks.index(k) for k in slot]) if slot else np.zeros(1,int); me.materials.clear(); [me.materials.append(new[k]) for k in ks]; me.polygons.foreach_set('material_index',remap[np.clip(ix,0,len(remap)-1)].astype(np.int32))
for at in list(me.attributes):
    if at.name not in('Col','position','sharp_edge','sharp_face','material_index','.corner_vert','.edge_verts','.corner_edge') and not at.name.startswith('.') and at.is_required is False:
        try: me.attributes.remove(at)
        except Exception: pass
flat_=kv.get('flat')=='1'                                                             # hard edged things need no normals in the file
bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o; me.color_attributes.active_color=me.color_attributes['Col']; bpy.ops.geometry.color_attribute_convert(domain='POINT',data_type='BYTE_COLOR'); me=o.data
co=np.zeros(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',co); st=1/float(kv.get('grid',1024)); me.vertices.foreach_set('co',np.round(co/st)*st)
me.validate(); me.update(); os.makedirs(os.path.dirname(out),exist_ok=True); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',use_selection=True,export_apply=False,export_normals=not flat_,export_texcoords=False,export_vertex_color='ACTIVE',export_materials='EXPORT',export_animations=False,export_yup=True); print('GLB',out,os.path.getsize(out)//1024,'KB','materials',ks,round(time.time()-t0,1))
