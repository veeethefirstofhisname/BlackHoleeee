"""figure, first half, inside Blender: one person (lib/gp/<who>.blend) -> a folder with everything that the second half (figure.py) needs:
raw.npz (points, corners, places in the pictures, weights, hairs, joints), raw.json (names, sizes) and pictures baked from the materials: colour, roughness, metal, normals in space.
args: who blend folder [key=value ...]   skin=4096 cloth=2048 (size of the finished pictures, cloth is baked twice as fine)   film=p06 (who gave the face: puts the new skin and eyes on people of the film)
Pictures of the skin hold only skin that can be seen: what lies under clothes is not in the mesh (cast.cut_skin) and stays empty."""
import sys; sys.path.insert(0,'/tmp/claude-0/s/952884577171/scratchpad/b3d/py')
from lib import *
import bmesh,cv2,json,re
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a=args(); who,path,out=a[:3]; opt=dict(x.split('=') for x in a[3:]); SKIN,CLOTH=int(opt.get('skin',4096)),int(opt.get('cloth',2048)); t0=time.time(); os.makedirs(out,exist_ok=True)
say=lambda *x:print('  %5.0f s'%(time.time()-t0),*x,flush=True)
reset(); s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=1; s.cycles.use_denoising=False; s.cycles.use_adaptive_sampling=False; s.render.threads_mode='FIXED'; s.render.threads=int(os.environ.get('OMP_NUM_THREADS','2'))
with bpy.data.libraries.load(path,link=False) as (src,dst):
    dst.collections=[c for c in(who+'f',who) if c in src.collections] or list(src.collections)[:1]
    if not dst.collections: dst.objects=list(src.objects)
for m_ in bpy.data.materials:                                                            # zips sewn before their teeth became a dark coil (gp_tailor.zip_mat)
    if m_.name.split('.')[0]!='zip' or not m_.node_tree: continue
    for nd_ in m_.node_tree.nodes:
        if nd_.type=='BSDF_PRINCIPLED': i_=nd_.inputs['Metallic']; [m_.node_tree.links.remove(l_) for l_ in list(i_.links)]; i_.default_value=0.
        for i_ in nd_.inputs:
            if i_.type=='RGBA' and not i_.is_linked and abs(i_.default_value[0]-.46)<.005 and abs(i_.default_value[1]-.43)<.005: i_.default_value=(.040,.040,.044,1.)
if dst.collections:                                                                     # people of the film: the finished person is <who>f, and <who> holds the finest strands
    s.collection.children.link(dst.collections[0]); objs=list(dst.collections[0].all_objects)
    if len(dst.collections)>1:
        near=[o for o in dst.collections[1].all_objects if o.type=='CURVES' and o.name.startswith(('strands_','front_','loose_'))]; objs=[o for o in objs if not(near and o.type=='CURVES' and o.name.startswith(('far_','strands_','front_','loose_')))]
        for o in near: o.name not in s.collection.all_objects and s.collection.objects.link(o)
        objs+=near
else: objs=[o for o in dst.objects if o]; [s.collection.objects.link(o) for o in objs]
objs=list(dict.fromkeys(objs))
if opt.get('film'):
    from complexion import renew; from eyes import living
    for c in dst.collections: renew(c,{who:opt['film']}); say('new skin and eyes',living(c))
for o in objs: o.hide_viewport=o.hide_render=False; o.hide_set(False)
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
# ------------------------------------------------------------------ materials
def surface(m):
    """the shader that carries the colour, and the output"""
    nt=m.node_tree; os_=[n for n in nt.nodes if n.type=='OUTPUT_MATERIAL']; o=next((n for n in os_ if n.is_active_output),os_[0] if os_ else None); best=None; seen=set()
    if o is None: return None,None
    if m.get('_p'): return nt.nodes[m['_p']],o
    st=[l.from_node for l in o.inputs[0].links]
    while st:
        n=st.pop(0)
        if n.name in seen: continue
        seen.add(n.name)
        if n.type=='BSDF_PRINCIPLED': return n,o
        if n.type in('EMISSION','BSDF_DIFFUSE','BSDF_GLOSSY','BSDF_GLASS') and best is None: best=n
        st+=[l.from_node for i in n.inputs for l in i.links if l.from_socket.type=='SHADER']
    return best,o
KEYS=dict(colour=('Base Color','Color'),rough=('Roughness',),metal=('Metallic',),alpha=('Alpha',),coat=('Coat Weight',))
def show(m,what):
    """the material sends out nothing but one of its values"""
    nt=m.node_tree; p,o=surface(m); i=next((p.inputs[k] for k in KEYS[what] if p is not None and k in p.inputs),None); e=nt.nodes.get('_e') or nt.nodes.new('ShaderNodeEmission'); e.name='_e'; e.inputs[1].default_value=1.
    if p is not None: m['_p']=p.name
    [nt.links.remove(l) for l in list(e.inputs[0].links)]; d=dict(colour=.5,rough=.6,metal=0.,alpha=1.,coat=0.)[what]
    if i is None: e.inputs[0].default_value=(d,d,d,1)
    elif i.links: nt.links.new(i.links[0].from_socket,e.inputs[0])
    else: v=i.default_value; e.inputs[0].default_value=tuple(v) if hasattr(v,'__len__') else (v,v,v,1)
    if '_o' not in m: m['_o']=o.inputs[0].links[0].from_node.name+'|'+str([q.identifier for q in o.inputs[0].links[0].from_node.outputs].index(o.inputs[0].links[0].from_socket.identifier)) if o.inputs[0].links else ''
    nt.links.new(e.outputs[0],o.inputs[0])
def flat(m,what):
    """a value that is the same everywhere needs no picture: the value, or None"""
    p,_=surface(m); i=next((p.inputs[k] for k in KEYS[what] if p is not None and k in p.inputs),None)
    if i is None: return dict(colour=.5,rough=.6,metal=0.,alpha=1.,coat=0.)[what]
    if i.links: return None
    v=i.default_value; return float(v[0]) if hasattr(v,'__len__') else float(v)
def alone(*o): bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for q in o]; bpy.context.view_layer.objects.active=o[0]
def bake(o,size,what,uv):
    """float picture of size x size, rows from below"""
    im=bpy.data.images.new('b',size,size,alpha=True,float_buffer=True,is_data=True); mats=[q for q in dict.fromkeys(o.data.materials) if q]
    for m in mats:
        if what!='normal': show(m,what)
        n=m.node_tree.nodes.get('_b') or m.node_tree.nodes.new('ShaderNodeTexImage'); n.name='_b'; n.image=im; m.node_tree.nodes.active=n; [setattr(k,'select',k==n) for k in m.node_tree.nodes]
    alone(o); b=s.render.bake; b.target='IMAGE_TEXTURES'; b.use_selected_to_active=False; b.margin=max(4,size//256); b.margin_type='EXTEND'; b.use_clear=True
    if what=='normal': b.normal_space='OBJECT'; b.normal_r,b.normal_g,b.normal_b='POS_X','POS_Y','POS_Z'; bpy.ops.object.bake(type='NORMAL',uv_layer=uv,normal_space='OBJECT',normal_r='POS_X',normal_g='POS_Y',normal_b='POS_Z',margin=b.margin,use_clear=True)
    else: bpy.ops.object.bake(type='EMIT',uv_layer=uv,margin=b.margin,use_clear=True)
    q=np.empty(size*size*4,np.float32); im.pixels.foreach_get(q); bpy.data.images.remove(im); return q.reshape(size,size,4)
srgb=lambda x:np.where(x<=.0031308,x*12.92,1.055*np.clip(x,1e-9,None)**(1/2.4)-.055)
def half(x): return (x[0::2,0::2]+x[1::2,0::2]+x[0::2,1::2]+x[1::2,1::2])*.25
def save8(x,name): cv2.imwrite(f'{out}/{name}.png',(np.clip(x,0,1)*255+.5).astype(np.uint8)[::-1,:,::-1] if x.ndim==3 else (np.clip(x,0,1)*255+.5).astype(np.uint8)[::-1],[cv2.IMWRITE_PNG_COMPRESSION,1])
def save16(x,name): cv2.imwrite(f'{out}/{name}.png',(np.clip(x,0,1)*65535+.5).astype(np.uint16)[::-1,:,::-1],[cv2.IMWRITE_PNG_COMPRESSION,1])
# ------------------------------------------------------------------ what is what
def role(o):
    n=o.name.lower(); m=' '.join(x.name.lower() for x in o.data.materials if x)
    if o.type=='CURVES': return 'hair'
    if n.split('.')[0].endswith('_wet'): return 'mouth'                                 # the red corner of the eye; its clear part (tears) stays out, see bare_
    if 'thing_' in n or n.split('.')[0].endswith('_props') or 'props' in n: return 'things'
    if 'eyelash' in n or 'lash' in n: return 'lashes'
    if re.search(r'eyebrow|browhair|(^|[._])brows?([._]|$)',n): return 'browmesh'
    if any(k in n for k in('teeth','tongue','gum','mouth')): return 'mouth'
    if n.startswith('specglass') or 'lens' in n or 'glass' in n or n.startswith('specs') or 'spectacle' in n: return 'glasses'
    if '_skin' in n or m.startswith('real_') or 'body' in n and 'skin' in m: return 'skin'
    if 'high-poly' in n or 'eyes' in n or m.startswith(('eye_','eyes_')) or re.search(r'(^|[._])eyes?([._]|$)',n): return 'eyes'
    if 'cap_' in m: return 'cap'
    return 'cloth'
R={}; [R.setdefault(role(o),[]).append(o) for o in objs if o.type in('MESH','CURVES')]; say(who,{k:[o.name for o in v] for k,v in R.items()})
arm=[o for o in objs if o.type=='ARMATURE']; J={}
for r in arm[:1]:
    for p in r.pose.bones: J[p.name]=[*(r.matrix_world@p.head),*(r.matrix_world@p.tail)]
AT=('free','trunk','limb','edge','low','inside')
def copy_(o,part,keep=None):
    """the finished shape of an object with its materials, places in the world, the old picture coordinates called UV and new ones called fg"""
    me=bpy.data.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg); me.transform(o.matrix_world)
    if o.matrix_world.determinant()<0: me.flip_normals()
    ms=[q.material for q in o.material_slots]; mi=np.empty(len(me.polygons),np.int32); me.polygons.foreach_get('material_index',mi); me.materials.clear(); [me.materials.append(m or bpy.data.materials.new('none')) for m in ms]; me.polygons.foreach_set('material_index',np.minimum(mi,max(len(ms)-1,0))); me.update()          # clear() also forgets which face has which material: buttons, soles and what is worn underneath would all get the first one
    q=bpy.data.objects.new('fg_%03d'%part,me); s.collection.objects.link(q); [q.vertex_groups.new(name=g.name) for g in o.vertex_groups if not q.vertex_groups.get(g.name)]
    if keep is not None:
        bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[bm.faces[i] for i in np.nonzero(~np.isin(mi,keep))[0]],context='FACES'); bm.to_mesh(me); bm.free()
    if not len(me.polygons): bpy.data.objects.remove(q,do_unlink=True); return None
    u=next((x for x in me.uv_layers if x.active_render),me.uv_layers[0] if len(me.uv_layers) else None)
    if u is None: me.uv_layers.new(name='UV'); alone(q); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=.002); bpy.ops.object.mode_set(mode='OBJECT')
    else:
        k=u.name; [me.uv_layers.remove(me.uv_layers[n]) for n in [x.name for x in me.uv_layers] if n!=k]; me.uv_layers[0].name='UV'
    me.uv_layers['UV'].active_render=True; me.uv_layers.active=me.uv_layers['UV']; me.uv_layers.new(name='fg',do_init=True); me.uv_layers['UV'].active_render=True
    at=me.attributes.new('part','INT','POINT'); at.data.foreach_set('value',np.full(len(me.vertices),part,np.int32)); return q
def joined(qs):
    qs=[q for q in qs if q]
    if not qs: return None
    alone(*qs)
    if len(qs)>1: bpy.ops.object.join()
    return bpy.context.view_layer.objects.active
def together(n,a,b):
    """numbers of the pieces that hang together"""
    l=np.arange(n)
    while True:
        m=np.minimum(l[a],l[b]); k=l.copy(); np.minimum.at(k,a,m); np.minimum.at(k,b,m); np.minimum.at(k,l[a],m); np.minimum.at(k,l[b],m); k=k[k]; k=k[k]
        if (k==l).all(): return np.unique(l,return_inverse=True)[1].reshape(-1)
        l=k
def islands(me,uv):
    """number of the island of every corner"""
    n=len(me.loops); lv=np.empty(n,np.int64); me.loops.foreach_get('vertex_index',lv); q=np.round(uv*32768).astype(np.int64); k=np.stack([lv,q[:,0],q[:,1]],1); _,i=np.unique(k,axis=0,return_inverse=True); i=i.reshape(-1); st=np.empty(len(me.polygons),np.int64); me.polygons.foreach_get('loop_start',st); lt=np.empty(len(me.polygons),np.int64); me.polygons.foreach_get('loop_total',lt); first=np.repeat(i[st],lt)
    return together(i.max()+1,first,i)[i],lv,st,lt
def get_uv(me,n='fg'): u=np.empty(len(me.loops)*2,np.float32); me.uv_layers[n].data.foreach_get('uv',u); return u.reshape(-1,2).astype(float)
def set_uv(me,u,n='fg'): me.uv_layers[n].data.foreach_set('uv',u.astype(np.float32).ravel())
def areas(me,uv,lb,lv,st,lt):
    v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); A=np.zeros(lb.max()+1); U=np.zeros(lb.max()+1); C=np.zeros((lb.max()+1,3))
    for k in range(1,int(lt.max())-1):
        g=lt>k+1; i,j,l=st[g],st[g]+k,st[g]+k+1; x=np.linalg.norm(np.cross(v[lv[j]]-v[lv[i]],v[lv[l]]-v[lv[i]]),axis=1)/2; d1,d2=uv[j]-uv[i],uv[l]-uv[i]; y=np.abs(d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0])/2; np.add.at(A,lb[i],x); np.add.at(U,lb[i],y); np.add.at(C,lb[i],x[:,None]*v[lv[i]])
    return A,U,C/np.maximum(A,1e-12)[:,None]
def shelves(uv,lb,margin):
    """plan B: islands in rows, tallest first"""
    n=lb.max()+1; lo=np.full((n,2),1e9); hi=-lo; [(np.minimum.at(lo[:,c],lb,uv[:,c]),np.maximum.at(hi[:,c],lb,uv[:,c])) for c in(0,1)]; w=hi-lo; best=None
    for W in np.linspace(.6,1.6,41)*math.sqrt(((w+margin).prod(1)).sum()):
        if w[:,0].max()+margin>W: continue
        x=y=h=0; P=np.zeros((n,2))
        for i in np.argsort(-w[:,1]):
            if x+w[i,0]+margin>W: x=0; y+=h; h=0
            P[i]=x,y; x+=w[i,0]+margin; h=max(h,w[i,1]+margin)
        z=max(W,y+h)
        if best is None or z<best[0]: best=(z,P)
    return ((uv-lo[lb])+best[1][lb]+margin/2)/best[0]
def quiet(o,tx):
    """threads that are finer than the picture are left out of the relief: half caught, they turn into dark blotches (Unreal draws its own threads, see `metres`). tx: texels per millimetre"""
    for m in o.data.materials:
        for n in (m.node_tree.nodes if m and m.node_tree else ()):
            if n.get('period'): q=float(n['period'])*1000*tx; n.outputs[0].default_value=float(np.clip((q-2.)/1.5,0,1)); say('   threads of',m.name,'texels apart %.1f'%q,'shown %.2f'%n.outputs[0].default_value)
def unfold(me):
    """buttons, rivets and the caps of cords come without a place in the old picture (all their corners lie on one point): each of them is laid out flat, once as seen from outside and once as seen from the body"""
    uv=get_uv(me); lb,lv,st,lt=islands(me,uv); A,U,C=areas(me,uv,lb,lv,st,lt); bad=(U<A*1e-4)&(A>0)
    if not bad.any(): return 0
    v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); nf=np.empty(len(me.polygons)*3); me.polygons.foreach_get('normal',nf); nf=nf.reshape(-1,3); own=np.repeat(np.arange(len(st)),lt); far=2*np.ptp(uv,0).max()+2
    for n,i in enumerate(np.nonzero(bad)[0]):
        c=np.nonzero(lb==i)[0]; x=v[lv[c]]; m=x.mean(0); a=np.linalg.svd(x-m,full_matrices=False)[2]; near=v[np.abs(v[:,2]-m[2])<.12]; ax=a[2]*(1 if a[2]@((m-near.mean(0))*[1,1,.2])>=0 else -1); e1,e2=a[0],a[1]; up=nf[own[c]]@ax>-.05          # the thin direction is the one to look along; walls go with the outside
        for side,q in((0,up),(1,~up)):
            if not q.any(): continue
            y=x[q]-m; h=y@ax*(1 if side==0 else -1); r=np.stack([y@e1,y@e2],1); l=np.linalg.norm(r,axis=1); p=np.sqrt(l*l+(h.max()-h)**2); uv[c[q]]=r/np.maximum(l,1e-9)[:,None]*p[:,None]+[far+n*.5,far+side*.5]          # the way over the edge counts too, so walls do not vanish
    set_uv(me,uv); return int(bad.sum())
def pack(o,size,weight=None):
    """every island gets room after its real size (times weight), nothing lies on top of anything else. Gives back texels per millimetre"""
    me=o.data; new=unfold(me); new and say('   laid out flat:',new,'buttons, rivets and caps of',o.name); uv=get_uv(me); lb,lv,st,lt=islands(me,uv); A,U,C=areas(me,uv,lb,lv,st,lt); k=np.sqrt(np.maximum(A,1e-10)/np.maximum(U,1e-12)); k=np.minimum(k,np.percentile(k[A>A.max()*.02],98)*4) if (A>A.max()*.02).any() else k
    v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); j=np.arange(len(lv))+1; j[st+lt-1]=st; k=np.minimum(k,1.2*np.bincount(lb,np.linalg.norm(v[lv[j]]-v[lv],axis=1),len(k))/np.maximum(np.bincount(lb,np.linalg.norm(uv[j]-uv,axis=1),len(k)),1e-12))      # a strip without breadth in the old picture must not become miles long
    w_=weight(A,C,lb,lv) if weight is not None else np.ones(len(A)); k=k*w_
    c=np.zeros((len(k),2)); n=np.bincount(lb,minlength=len(k)); [np.add.at(c[:,i],lb,uv[:,i]) for i in(0,1)]; c/=n[:,None]; q=(uv-c[lb])*k[lb][:,None]; f=np.sqrt(np.abs(k*k*U).sum()); q=q/max(f,1e-9)*.5+.5; set_uv(me,q); ok=False
    try:
        alone(o); me.uv_layers.active=me.uv_layers['fg']; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True,rotate_method='ANY',scale=True,margin_method='FRACTION',margin=6./size,shape_method='CONCAVE' if len(k)<400 else 'AABB'); bpy.ops.object.mode_set(mode='OBJECT'); u=get_uv(me); ok=u.min()>-1e-3 and u.max()<1.001 and np.ptp(u,0).max()>.9
    except Exception as e: say('pack_islands',repr(e)[:200]); bpy.ops.object.mode_set(mode='OBJECT') if o.mode!='OBJECT' else None
    if not ok: lb2=islands(me,q)[0]; u=shelves(q,lb2,8./size); set_uv(me,u)
    _,U2,_=areas(me,u,*[x for x in(lb,lv,st,lt)]); mi=np.empty(len(me.polygons),np.int32); me.polygons.foreach_get('material_index',mi); lp=lb[st]          # every material must have its own place in the picture, otherwise it gets the colour of whatever lies there
    for j,m in enumerate(me.materials):
        q=np.unique(lp[mi==j]); a_,t_=float(A[q].sum()),float(U2[q].sum())*size*size; assert not(a_>2e-5 and t_<4),f'{o.name}: no place in the picture for {m.name if m else j} ({a_*1e4:.1f} square centimetres)'
    me.uv_layers['UV'].active_render=True; q=(w_>.9)&(w_<1.1); q=q if A[q].sum()>.2*A.sum() else np.ones(len(A),bool); d=np.sqrt(U2[q].sum()/max(A[q].sum(),1e-9))*size/1000;          # how fine the cloth is that one sees, not the lining
    say('   packed',o.name,'islands',len(k),'filled %.2f'%U2.sum(),'texels per mm %.2f'%d,'' if ok else '(plan B)'); return d
D={}; I=dict(who=who,slots={},parts={},carry={},joints=J,hairs={},props={k:(v if isinstance(v,(int,float,str,bool)) else str(v)) for c in dst.collections for k,v in c.items()}); part=0
def dump(key,o,uvs=('fg',)):
    me=o.data; n=len(me.vertices); v=np.empty(n*3,np.float32); me.vertices.foreach_get('co',v); me.calc_loop_triangles(); m=len(me.loop_triangles); tl=np.empty(m*3,np.int32); me.loop_triangles.foreach_get('loops',tl); lv=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',lv); tm=np.empty(m,np.int32); me.loop_triangles.foreach_get('material_index',tm); cn=np.empty(len(me.loops)*3,np.float32); me.corner_normals.foreach_get('vector',cn); pt=np.zeros(n,np.int32); me.attributes['part'].data.foreach_get('value',pt)
    D.update({key+'|v':v.reshape(-1,3),key+'|tl':tl.reshape(-1,3),key+'|lv':lv,key+'|tm':tm.astype(np.int16),key+'|n':cn.reshape(-1,3),key+'|part':pt.astype(np.int16)}); [D.__setitem__(key+'|uv_'+u,get_uv(me,u).astype(np.float32)) for u in uvs]
    for k in AT:
        x=me.attributes.get(k)
        if x and x.domain=='POINT' and x.data_type=='FLOAT': y=np.empty(n,np.float32); x.data.foreach_get('value',y); D[key+'|a_'+k]=y
    gi,gv,gw=[],[],[]
    if len(o.vertex_groups):
        for q in me.vertices:
            for g in q.groups:
                if g.weight>.0005: gi.append(g.group); gv.append(q.index); gw.append(g.weight)
    D.update({key+'|gi':np.array(gi,np.int16),key+'|gv':np.array(gv,np.int32),key+'|gw':np.array(gw,np.float32)}); I['slots'][key]=dict(groups=[g.name for g in o.vertex_groups],mats=[m.name if m else '' for m in me.materials]); say('   kept',key,n,'points',m,'triangles, groups',len(o.vertex_groups),'weights',len(gw))
def named(o):
    global part; part+=1; I['parts'][part]=o.name; b=o.parent_bone if o.parent_type=='BONE' else o.get('bone')
    if b: I['carry'][part]=str(b)
    return part
def maps(key,o,size,fine=1,more=()):
    """colour, normals, roughness, metal of a joined object in its new places"""
    S=size*fine; mats=[m for m in o.data.materials if m]; n=bake(o,S,'normal','fg')[...,:3]; m_=np.abs(n).sum(2)<1e-6
    if fine==2: n=half(n)
    save16(n,key+'_n'); c=bake(o,S,'colour','fg')[...,:3]; c=half(c) if fine==2 else c; save8(srgb(np.clip(c,0,1)),key+'_c'); r=np.zeros((size//2,size//2,3),np.float32); r[...,1]=bake(o,size//2,'rough','fg')[...,0]
    if any(flat(m,'metal')!=0 for m in mats): r[...,2]=bake(o,size//2,'metal','fg')[...,0]
    save8(r,key+'_r'); al=False
    if any(flat(m,'alpha')!=1. for m in mats): save8(bake(o,min(size,2048),'alpha','fg')[...,0],key+'_a'); al=True
    I['slots'].setdefault(key,{}).update(size=size,alpha=al); say('   baked',key,size)
# ------------------------------------------------------------------ skin: only what is seen; the layer under the clothes goes with them
under=[]
for o in R.get('skin',[]):
    p=named(o); ms=[m.material.name.lower() if m.material else '' for m in o.material_slots]; un=[i for i,m in enumerate(ms) if 'underlayer' in m]; sk=copy_(o,p,[i for i in range(len(ms)) if i not in un] if un else None)
    if un: q=named(o); I['parts'][q]=o.name+'|under'; under.append(copy_(o,q,un))
    hz=J['neck01'][2] if 'neck01' in J else None
    def weight(A,C,lb,lv,me=sk.data):
        """face and hands fine, arms and legs coarser, what lies inside the mouth and the skin under the hair coarser still"""
        w=np.ones(len(A)); top=C[:,2].max(); h=top-.32 if hz is None else hz-.03; limb=(C[:,2]<h)&(A>.012); w[limb]=.55; return w
    pack(sk,SKIN,weight); T=BVHTree.FromPolygons([v.co[:] for v in sk.data.vertices],[p_.vertices[:] for p_ in sk.data.polygons]); vn=np.empty(len(sk.data.vertices)*3); sk.data.vertices.foreach_get('normal',vn); vn=vn.reshape(-1,3); th=np.full(len(vn),.05,np.float32); g=np.random.default_rng(1); C_=g.normal(0,.35,(6,3))
    for i,v in enumerate(sk.data.vertices):
        n=vn[i]; d=[]
        for c in C_: r=T.ray_cast(v.co-Vector(n)*.0006,Vector(c-n).normalized(),.05); d.append(r[3] if r[0] is not None else .05)
        th[i]=np.mean(np.sort(d)[:4])
    D['skin|thick']=th; dump('skin',sk,('fg','UV')); maps('skin',sk,SKIN)
# ------------------------------------------------------------------ clothes: at most four slots
G=[]
for o in R.get('cloth',[]): q=copy_(o,named(o)); q and G.append([sum(p.area for p in q.data.polygons),[q],o.name])
G.sort(key=lambda g:-g[0]); shoe=[g for g in G if 'shoe' in g[2].lower() or 'boot' in g[2].lower()]; tiny=[g for g in G if g[0]<.03 and g not in shoe]
for g in tiny:                                                                          # buttons, hat bands, belts: with the piece that they sit on
    c=np.mean([v.co[:] for v in g[1][0].data.vertices],0); near=min([h for h in G if h not in tiny],key=lambda h:min(np.linalg.norm(np.array(v.co[:])-c) for v in list(h[1][0].data.vertices)[::7])); near[1]+=g[1]; G.remove(g)
while len(G)>4: x,y=G[-1],G[-2]; x[2]+='+'+y[2]; x[1]+=y[1]; x[0]+=y[0]; G=G[:-2]+[x]; G.sort(key=lambda g:-g[0])
G.sort(key=lambda g:(g in shoe,-np.mean([v.co[2] for v in g[1][0].data.vertices][::5])))
under=[u for u in under if u]; assert under or not any('underlayer' in (m.name if m else '') for o in R.get('skin',[]) for m in o.data.materials),'what is worn underneath got lost'
if under and G: G[0][1]+=under
for i,(ar,qs,n) in enumerate(G):
    o=joined(qs); k='cloth_%d'%(i+1); up={p for p,x in I['parts'].items() if x.endswith('|under')}; pa=np.empty(len(o.data.vertices),np.int32); o.data.attributes['part'].data.foreach_get('value',pa)
    ins=np.zeros(len(o.data.vertices)); q=o.data.attributes.get('inside'); q is not None and q.domain=='POINT' and q.data.foreach_get('value',ins)
    def weight(A,C,lb,lv):
        """buttons twice as fine, the inner side of the cloth less than half as fine (it took as much of the picture as the outer one), what nobody sees coarse"""
        m=lambda x:np.bincount(lb,x,minlength=len(A))/np.maximum(np.bincount(lb,minlength=len(A)),1); f=np.where(A<6e-4,2.2,1.); q=(m(ins[lv])>.8)&(A>=6e-4); f[q]=.45; f[m(np.isin(pa[lv],list(up)).astype(float))>.5]=.12; say('   inner sides',int(q.sum()),'islands, %.0f %% of the cloth'%(100*A[q].sum()/A.sum())); return f
    sz=CLOTH if ar>.25 or 'shoe' in n.lower() else CLOTH//2; tx=pack(o,sz,weight); dump(k,o); quiet(o,tx); I['slots'][k]['names']=n; I['slots'][k]['area']=round(ar,3); I['slots'][k]['metres']=round(sz/tx/1000,3); I['slots'][k]['fuzz']=max([float(q.get('fuzz',.45)) for q in o.data.materials if q] or [.45]); maps(k,o,sz,2)
def bare_(o,part):
    """without the clear layers of the new eyes (cornea, tears): the figure gets its own wet front, and baked they would be black"""
    k=[i for i,q in enumerate(o.material_slots) if not(q.material and q.material.name.startswith('clear_'))]; return copy_(o,part,k if len(k)<len(o.material_slots) else None)
for key,sz in(('things',2048),('glasses',1024),('mouth',1024)):
    qs=[(bare_ if key=='mouth' else copy_)(o,named(o)) for o in R.get(key,[])]; o=joined(qs)
    if o: pack(o,sz); dump(key,o); maps(key,o,sz,1)
# ------------------------------------------------------------------ eyes, lashes: their own pictures in their own places
for key,src_,sz in(('eyes','eyes',2048),('lashes','lashes',1024),('browmesh','browmesh',1024)):
    qs=[bare_(o,named(o)) for o in R.get(src_,[])]; o=joined(qs)
    if o:
        dump(key,o,('UV',)); own=[n.image for m in o.data.materials if m and m.name.startswith('eyeball_') for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and n.name!='_b']
        if key=='eyes' and own:                                                         # the new eyes: their picture is the front of the eye, 24.8 mm wide, the side of the nose on the right. The eyeball is wider than that, so a baked picture would miss most of it
            w_,h_=own[0].size; q=np.empty(w_*h_*4,np.float32); own[0].pixels.foreach_get(q); save8(q.reshape(h_,w_,4)[...,:3],'eyes_own'); I['slots'][key]['own']=dict(wide=24.8,iris=5.85,pupil=1.80); say('   the eyes bring their own picture',w_)
        u=get_uv(o.data,'UV'); set_uv(o.data,u-np.floor(u.min(0)) if u.min()<0 or u.max()>1 else u,'UV'); c=bake(o,sz,'colour','UV')[...,:3]; al=bake(o,sz,'alpha','UV')[...,0]
        im=[n.image for m in o.data.materials if m for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and n.name!='_b']; I['slots'][key].update(images=[bpy.path.abspath(i.filepath) for i in im]); save8(np.dstack([al,al,al]),key+'_a'); save8(srgb(np.clip(c,0,1)),key+'_c')
for o in R.get('cap',[]): q=copy_(o,named(o)); q and dump('cap',q,('UV',))
# ------------------------------------------------------------------ hairs
def hue(m):
    """melanin, red, share of white hairs, out of the nodes; and every number that a shader of hair holds"""
    mel,red,grey=.5,.3,0.; nt=m.node_tree; r={k:float(m[k]) for k in m.keys() if isinstance(m[k],(int,float))}
    for x in nt.nodes:
        if x.type=='MATH' and x.operation=='MULTIPLY' and not x.inputs[0].links and x.inputs[1].links and x.inputs[1].links[0].from_node.type=='MATH' and x.inputs[1].links[0].from_node.operation=='ADD': mel=x.inputs[0].default_value
        if x.type=='MATH' and x.operation=='LESS_THAN' and x.inputs[0].links and not x.inputs[1].links: grey=x.inputs[1].default_value
        if x.type=='BSDF_HAIR_PRINCIPLED' and x.parametrization=='MELANIN':
            red=x.inputs['Melanin Redness'].default_value
            if not x.inputs['Melanin'].links: mel=x.inputs['Melanin'].default_value
    for x in nt.nodes:
        if x.type in('BSDF_HAIR_PRINCIPLED','BSDF_HAIR','BSDF_PRINCIPLED'): r[x.name]={i.name:(list(i.default_value)[:3] if hasattr(i.default_value,'__len__') else i.default_value) for i in x.inputs if hasattr(i,'default_value') and i.type in('VALUE','RGBA')}
    return dict(mel=float(mel),red=float(red),grey=float(grey),nodes=r)
for i,o in enumerate(R.get('hair',[])):
    c=o.evaluated_get(dg).data; n=np.empty(len(c.curves),np.int32); c.curves.foreach_get('points_length',n); P=np.empty(len(c.points)*3,np.float32); c.points.foreach_get('position',P); P=P.reshape(-1,3); M=np.array(o.matrix_world); P=(P@M[:3,:3].T+M[:3,3]).astype(np.float32); ra=c.attributes.get('radius'); q=np.full(len(P),4e-5,np.float32); ra and ra.data.foreach_get('value',q)
    D.update({f'hair{i}|n':n,f'hair{i}|p':P,f'hair{i}|r':q})
    for x in c.attributes:                                                              # one number for every hair: lighter or darker
        if x.domain=='CURVE' and x.data_type=='FLOAT': y=np.empty(len(n),np.float32); x.data.foreach_get('value',y); D[f'hair{i}|c_{x.name}']=y
    I['hairs'][f'hair{i}']=dict(name=o.name,bone=str(o.get('bone','')),count=len(n),mat=c.materials[0].name if len(c.materials) and c.materials[0] else '',**(hue(c.materials[0]) if len(c.materials) and c.materials[0] else {})); say('   hairs',o.name,len(n),len(P))
np.savez(out+'/raw.npz',**D); json.dump(I,open(out+'/raw.json','w'),indent=1,default=str); say('DUMPED',who,'%.0f MB'%(sum(os.path.getsize(out+'/'+f) for f in os.listdir(out))/1e6))
