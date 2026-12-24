"""one person -> one GLB for Unreal: skin, eyes and clothes keep their pictures, hair becomes thin ribbons. args: name out.glb [threads]"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
import bmesh
a=args(); who,out=a[0],a[1]; T=int(a[2]) if len(a)>2 else 2; t0=time.time(); reset(); s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=1; s.render.threads_mode='FIXED'; s.render.threads=T
TMP=ROOT+'unreal/tex/'; os.makedirs(TMP,exist_ok=True)
P_=os.path.join(os.environ.get('PPDIR',ROOT+'lib/pp'),who+'.blend')
with bpy.data.libraries.load(P_ if os.path.exists(P_) else ROOT+f'lib/pp/{who}.blend',link=False) as (src,dst): dst.collections=[c for c in(who+'f',who) if c in src.collections]
C=dst.collections[0]; s.collection.children.link(C)
if who!='driver_': from complexion import renew; from eyes import living; renew(C); print('eyes, lashes, skin',living(C))          # the same skin and clear eyes as in the pictures
FINE=[o for o in dst.collections[1].all_objects if o.type=='CURVES' and o.name.startswith(('strands_','front_','loose_'))] if len(dst.collections)>1 else []; [s.collection.objects.link(o) for o in FINE]; dg=bpy.context.evaluated_depsgraph_get(); g=np.random.default_rng(7)
def surface(m):
    nt=m.node_tree
    if m.get('_p'): return nt.nodes[m['_p']],next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL' and (n.is_active_output or sum(q.type=='OUTPUT_MATERIAL' for q in nt.nodes)==1))
    o=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output) if any(n.type=='OUTPUT_MATERIAL' and n.is_active_output for n in nt.nodes) else next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'); st=[l.from_node for l in o.inputs[0].links]; seen=set(); em=None
    while st:
        n=st.pop(0)
        if n in seen: continue
        seen.add(n)
        if n.type=='BSDF_PRINCIPLED': return n,o
        if n.type in('EMISSION','BSDF_DIFFUSE','BSDF_GLOSSY','BSDF_GLASS') and em is None: em=n
        st+=[l.from_node for i in n.inputs for l in i.links if l.from_socket.type=='SHADER']
    return em,o
def show(m,what):
    """the material sends out nothing but its colour, or how solid it is"""
    nt=m.node_tree; p,o=surface(m); i=(p.inputs.get('Base Color') or p.inputs.get('Color')) if what=='colour' else p.inputs.get('Alpha'); e=m.get('_e'); e=nt.nodes[e] if e else nt.nodes.new('ShaderNodeEmission'); m['_e']=e.name; m['_p']=p.name; e.inputs[1].default_value=1.
    for l in list(e.inputs[0].links): nt.links.remove(l)
    if i is None: e.inputs[0].default_value=(1,1,1,1) if what!='colour' else (.5,.5,.5,1)
    elif i.links: nt.links.new(i.links[0].from_socket,e.inputs[0])
    else: v=i.default_value; e.inputs[0].default_value=tuple(v) if hasattr(v,'__len__') else (v,v,v,1)
    nt.links.new(e.outputs[0],o.inputs[0])
def alone(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
def bake(o,size,what):
    im=bpy.data.images.new('b',size,size,alpha=False,float_buffer=True); im.colorspace_settings.name='Non-Color'
    for m in {q for q in o.data.materials if q}:
        show(m,what); n=m.node_tree.nodes.get('_b') or m.node_tree.nodes.new('ShaderNodeTexImage'); n.name='_b'; n.image=im; m.node_tree.nodes.active=n; [setattr(k,'select',k==n) for k in m.node_tree.nodes]
    alone(o); b=s.render.bake; b.target='IMAGE_TEXTURES'; b.use_selected_to_active=False; b.margin=max(4,size//128); b.margin_type='EXTEND'; bpy.ops.object.bake(type='EMIT',target='IMAGE_TEXTURES'); q=np.zeros(size*size*4,np.float32); im.pixels.foreach_get(q); bpy.data.images.remove(im); return q.reshape(size,size,4)[...,:3]
def solidity(o):
    """how solid each corner is, through the cut-out pictures"""
    for m in {q for q in o.data.materials if q}: show(m,'alpha')
    ca=o.data.color_attributes.new('_a','FLOAT_COLOR','CORNER'); o.data.color_attributes.active_color=ca; alone(o); s.render.bake.target='VERTEX_COLORS'; bpy.ops.object.bake(type='EMIT',target='VERTEX_COLORS'); q=np.zeros(len(ca.data)*4,np.float32); ca=o.data.color_attributes['_a']; ca.data.foreach_get('color',q); o.data.color_attributes.remove(ca); return q.reshape(-1,4)[:,0]
srgb=lambda x:np.where(x<=.0031308,x*12.92,1.055*np.clip(x,1e-9,None)**(1/2.4)-.055)
def picture(rgb,name,alpha=None,q=90):
    from PIL import Image; v=(np.clip(srgb(np.clip(rgb,0,1)),0,1)*255+.5).astype(np.uint8)[::-1]
    if alpha is None: p=TMP+f'{who}_{name}.jpg'; Image.fromarray(v).save(p,quality=q,subsampling=0 if name=='skin' else 2,optimize=True)
    else: p=TMP+f'{who}_{name}.png'; Image.fromarray(np.dstack([v,(np.clip(alpha,0,1)*255+.5).astype(np.uint8)[::-1]])).save(p,optimize=True)
    return p
def textured(name,path,rough,cut=False,spec=.5):
    m=bpy.data.materials.new('TX_'+name); m.use_nodes=True; nt=m.node_tree; p=nt.nodes['Principled BSDF']; i=nt.nodes.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(path); nt.links.new(i.outputs[0],p.inputs['Base Color']); p.inputs['Roughness'].default_value=rough; p.inputs['Metallic'].default_value=0.
    if cut: r=nt.nodes.new('ShaderNodeMath'); r.operation='ROUND'; nt.links.new(i.outputs[1],r.inputs[0]); nt.links.new(r.outputs[0],p.inputs['Alpha']); m.use_backface_culling=False
    return m
VC={}
def plain(kind,rough,metal=0.,alpha=None):
    """colour kept in the corners"""
    k=f'GL_{kind}_{int(round(rough*5)*2):02d}'
    if k not in VC:
        m=bpy.data.materials.new(k); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']; c=m.node_tree.nodes.new('ShaderNodeVertexColor'); c.layer_name='Col'; m.node_tree.links.new(c.outputs[0],p.inputs['Base Color']); p.inputs['Roughness'].default_value=rough; p.inputs['Metallic'].default_value=metal; m.use_backface_culling=False
        if alpha: p.inputs['Alpha'].default_value=alpha; m.surface_render_method='BLENDED'
        VC[k]=m
    return VC[k]
def paint(me,rgb):
    ca=me.color_attributes.get('Col') or me.color_attributes.new('Col','FLOAT_COLOR','POINT'); q=np.ones((len(me.vertices),4),np.float32); q[:,:3]=rgb; ca.data.foreach_set('color',q.ravel())
def tris(o): return sum(max(p.loop_total-2,1) for p in o.data.polygons)
def fewer(o,n):
    t=tris(o)
    if t>n: alone(o); d=o.modifiers.new('d','DECIMATE'); d.ratio=n/t; d.use_collapse_triangulate=True; bpy.ops.object.modifier_apply(modifier='d')
def mixed(v):
    """a colour that is mixed from two others: their middle"""
    n=v.links[0].from_node if v is not None and v.links else None
    if n is not None and n.type in('MIX','MIX_RGB'): c=[np.array(i.default_value[:3]) for i in n.inputs if i.type=='RGBA' and not i.links]; return np.mean(c,0) if c else np.array([.5,.5,.5])
    return np.array([.5,.5,.5])
done=[]; hair=[]
for o in list(C.all_objects):
    if o.type=='CURVES':
        if not(FINE and o.name.startswith('far_')): hair.append(o)
        else: o.hide_set(True)
        continue
    if o.type!='MESH' or o.name.startswith('specglass'): o.hide_render=True; continue      # Nanite draws no see-through parts, and clean lenses do not show
    me=bpy.data.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg); me.transform(o.matrix_world); q=bpy.data.objects.new(o.name.replace(who+'.',''),me); s.collection.objects.link(q); o.hide_render=True; o.hide_set(True); n=q.name; ms=[m for m in me.materials if m]; mn=ms[0].name if ms else ''; uv=len(me.uv_layers)>0
    if n.endswith('_skin_f'): p=picture(bake(q,2048,'colour'),'skin',q=91); fewer(q,26000); new=textured('skin',p,.48)
    elif mn.startswith(('eye_','eyes_')):                                                      # the clear cornea is cut away, the iris behind it stays
        from PIL import Image; im=next(x.image for x in ms[0].node_tree.nodes if x.type=='TEX_IMAGE'); p=TMP+f'{who}_eye.png'; e=np.asarray(Image.open(bpy.path.abspath(im.filepath)).convert('RGBA').resize((1024,1024),Image.LANCZOS)).astype(np.float32)/255.; v=np.where(e[...,:3]<=.04045,e[...,:3]/12.92,((e[...,:3]+.055)/1.055)**2.4); w=np.clip((np.maximum(v[...,0],v[...,2])-.30)/.14,0,1)[...,None]
        if mn.startswith('eyes_'): v=v*1.16*(1-w)+v*np.array([1.374,1.36,1.346])*w                                                                       # iris a little clearer, the white brighter, see eyes.py
        Image.fromarray((np.dstack([np.clip(srgb(np.clip(v,0,1)),0,1),e[...,3]])*255+.5).astype(np.uint8)).save(p,optimize=True); new=textured('eye',p,.06,True)
    elif 'eyelash' in n or 'eyebrow' in n: k='lash' if 'lash' in n else 'brow'; c=bake(q,512,'colour'); al=bake(q,512,'alpha')[...,0]; p=picture(c,k,al); new=textured(k,p,.7,True)
    elif mn.startswith('cap_'):
        so=solidity(q); me=q.data; st=np.zeros(len(me.polygons),np.int32); me.polygons.foreach_get('loop_start',st); k=np.add.reduceat(so,st)/np.array([p.loop_total for p in me.polygons]); bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[bm.faces[int(i)] for i in np.nonzero(k<dict(p03=.12).get(who,.55))[0]],context='FACES'); bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if e.is_boundary],sides=14); bm.to_mesh(me); bm.free(); fewer(q,5000); c=surface(ms[0])[0].inputs['Base Color'].default_value; paint(q.data,np.array(c[:3])*.85); new=plain('hair',.6)
    elif uv and '_placket' not in n: big='shoes' not in n and 'fedora' not in n; k=n.split('_f')[0].replace('.','_')+('_'+n.split('_f_')[1] if '_f_' in n else ''); p=picture(bake(q,2048 if big else 1024,'colour'),k,q=86); fewer(q,int(os.environ.get('CLOTH',36000)) if big else 4000); new=textured(k,p,.82 if big else .5)
    else:
        i=0; col=np.zeros((len(me.vertices),3)); kinds=[]
        for m in ms:
            w,_=surface(m); v=w.inputs.get('Base Color') or w.inputs.get('Color') if w else None; c=np.array(v.default_value[:3]) if v is not None and not v.links else mixed(v); mt=w.inputs.get('Metallic') if w else None; tr=w.inputs.get('Transmission Weight') if w else None; kinds.append(('glass' if ('glass' in m.name and 'lens' not in m.name) or (tr is not None and tr.default_value>.5) else 'metal' if mt is not None and mt.default_value>.5 else 'solid',c))
        if '_placket' in n: im=bake(q,512,'colour'); c=im[im.sum(2)>0].reshape(-1,3).mean(0) if (im.sum(2)>0).any() else np.array([.6,.6,.6]); kinds=[('solid',c)]
        for p in me.polygons: col[list(p.vertices)]=kinds[min(p.material_index,len(kinds)-1)][1]
        paint(me,col); idx=[p.material_index for p in me.polygons]; me.materials.clear(); [me.materials.append(plain(k,.05 if k=='glass' else .3 if k=='metal' else .5,.85 if k=='metal' else 0.,.18 if k=='glass' else None)) for k,_ in kinds]; [setattr(p,'material_index',min(i,len(kinds)-1)) for p,i in zip(me.polygons,idx)]; done.append(q); continue
    me=q.data; me.materials.clear(); me.materials.append(new); [setattr(p,'material_index',0) for p in me.polygons]
    if 'Col' not in me.color_attributes: paint(me,(1,1,1))
    done.append(q); print('part',n,tris(q),round(time.time()-t0,1),flush=True)
def strands(o):
    """each hair as a narrow band that faces outwards"""
    c=o.data; n=np.zeros(len(c.curves),np.int32); c.curves.foreach_get('points_length',n); f=np.r_[0,np.cumsum(n)[:-1]]; P=np.zeros(len(c.points)*3,np.float32); c.points.foreach_get('position',P); P=P.reshape(-1,3); M=np.array(o.matrix_world); P=P@M[:3,:3].T+M[:3,3]; kind=o.name.split('_')[0]; j_=np.ones(max(len(P)-1,1),bool); j_[f[1:]-1]=False; long=float(np.median(np.add.reduceat(np.r_[np.linalg.norm(np.diff(P,axis=0),axis=1)*j_,0],f)))
    # number of hairs, points on each, half width at the root and at the tip: as fine as the real ones where they are seen, a broad layer only underneath
    top,m,w0,w1=dict(far=(2600,5,.00065,.00030),farfront=(1600,6,.00030,.00012),front=(5000,5,.00022,.00008),loose=(1300,3,.00005,.00003),strands=(14000,5,.00023,.00008),beard=(9000,2,.000065,.000035) if long<.003 else (5000,3,.00010,.00005),brows=(3000,3,.00009,.00004))[kind]
    ids=np.arange(len(n)); ids=ids[n>=2]; ids=np.sort(g.permutation(ids)[:top]); u=np.linspace(0,1,m); X=np.zeros((len(ids),m,3))
    for j,i in enumerate(ids): t_=u*(n[i]-1); k=np.minimum(t_.astype(int),n[i]-2); w=(t_-k)[:,None]; X[j]=P[f[i]+k]*(1-w)+P[f[i]+k+1]*w
    cen=P[f].mean(0); T_=np.gradient(X,axis=1); T_/=np.linalg.norm(T_,axis=2,keepdims=True)+1e-9; O=X-cen; O/=np.linalg.norm(O,axis=2,keepdims=True)+1e-9; X=X-O*(.0018 if kind=='far' and FINE else 0.); S=np.cross(T_,O); S/=np.linalg.norm(S,axis=2,keepdims=True)+1e-9; w=(w0+(w1-w0)*u**1.5)[None,:,None]*g.uniform(.7,1.3,len(ids))[:,None,None]
    V=np.stack([X-S*w,X+S*w],2).reshape(-1,3); b=(np.arange(len(ids))[:,None]*m+np.arange(m-1)[None]).ravel()*2; F=np.stack([b,b+1,b+3,b+2],1)
    ht=c.materials[0].node_tree.nodes; mel=.5; red=.3; grey=0.
    for x in ht:
        if x.type=='MATH' and x.operation=='MULTIPLY' and not x.inputs[0].links and x.inputs[1].links and x.inputs[1].links[0].from_node.type=='MATH' and x.inputs[1].links[0].from_node.operation=='ADD': mel=x.inputs[0].default_value
        if x.type=='MATH' and x.operation=='LESS_THAN' and x.inputs[0].links and not x.inputs[1].links: grey=x.inputs[1].default_value
        if x.type=='BSDF_HAIR_PRINCIPLED' and x.parametrization=='MELANIN': red=x.inputs['Melanin Redness'].default_value
    r=g.random(len(ids)); me_=mel*(.72+.56*r); c_=np.exp(-np.array([.419,.697,1.37])*np.maximum(me_,.02)[:,None]*4.2*(1-red*.3))*np.array([.34,.28,.225])*1.35+.006; dark=c_.copy(); wh=g.random(len(ids))<grey; c_[wh]=np.array([.40,.392,.385])*g.uniform(.65,1.15,wh.sum())[:,None]*(1.25 if grey>.6 else 1.); soft=np.clip((.6-grey)/.3,0,1)*.6; c_[wh]=c_[wh]*(1-soft)+dark[wh]*soft; sh=(.62+.48*u)[None,:,None]; K=np.repeat((c_[:,None]*sh)[:,:,None],2,2).reshape(-1,3)
    me=bpy.data.meshes.new(o.name+'_r'); me.from_pydata(V.tolist(),[],F.tolist()); paint(me,K); me.materials.append(plain('hair',.6)); [setattr(p,'use_smooth',True) for p in me.polygons]; N_=np.cross(S,T_); N_*=np.sign((N_*O).sum(2,keepdims=True))+1e-9; nn=np.stack([N_-S*.7,N_+S*.7],2).reshape(-1,3); nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-9; me.normals_split_custom_set_from_vertices(nn.tolist()); q=bpy.data.objects.new(o.name+'_r',me); s.collection.objects.link(q); print('hair',o.name,len(ids),'melanin',round(mel,2),'grey',round(grey,2)); return q
for o in hair+FINE: o.hide_set(True); done.append(strands(o))
for q in done:                                                                        # one name for the picture coordinates in all parts
    if not q.data.uv_layers: q.data.uv_layers.new(name='UV')
    while len(q.data.uv_layers)>1: q.data.uv_layers.remove(next(u for u in q.data.uv_layers if not u.active_render))
    q.data.uv_layers[0].name='UV'
    for at in list(q.data.attributes):
        if at.name not in('Col','UV','position','sharp_edge','sharp_face','material_index','custom_normal') and not at.name.startswith('.') and not at.is_required:
            try: q.data.attributes.remove(at)
            except Exception: pass
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in done]; bpy.context.view_layer.objects.active=done[0]; bpy.ops.object.join(); o=bpy.context.view_layer.objects.active; o.name=o.data.name=who; me=o.data; co=np.zeros(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',co); me.vertices.foreach_set('co',np.round(co*16384)/16384); me.validate(); me.update(); me.color_attributes.active_color=me.color_attributes['Col']; me.color_attributes.render_color_index=me.color_attributes.find('Col'); alone(o)
bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',use_selection=True,export_apply=False,export_normals=True,export_texcoords=True,export_vertex_color='ACTIVE',export_all_vertex_colors=False,export_materials='EXPORT',export_image_format='AUTO',export_animations=False,export_yup=True); print('GLB',out,os.path.getsize(out)//1024,'KB triangles',tris(o),[m.name for m in me.materials],round(time.time()-t0,1))
