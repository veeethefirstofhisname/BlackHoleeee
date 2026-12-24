"""the camera rides with the train. What belongs to the coach stays where it is in the picture and is rendered a few times only; the world outside is rendered as key pictures, masts and wires on a layer of their own.
args: view tag width samples first last what=world|mast|seat|rest|sunny|tint|sky|train|mirror|panes [step=5 only= ad= region=x0,y0,x1,y1 libs= near=]
world: landscape, bridge and the other coaches, without the own coach (what the own coach hides is left out, mask file mask.png)
seat: the own coach and the people in it, everything outside cut out; rest: the same without the sun on it, sunny: only what the sun does in it; tint: how much of each colour the panes let through
mast: masts and wires alone, on nothing
mirror: only what the outer panes mirror, a picture for every moment, may be smaller; then rest and sunny leave it out (view window)
panes: where exactly the outer side of a pane is seen, once in full size: there the mirror image ends sharply
bare: the same track without the train, so that the composer knows its shadow (region= fixed, or the deck beside the train: gap=pictures between two world pictures, back=metres behind the nose)
view fly: beside the train over the viaduct, the camera also moves along the train. There the world pictures hold the land with the shadow of the train, train: the train alone, lit by the land round it; the railings go with the masts"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from scene import *; from train import *; from mathutils import Matrix,Vector
a=args(); name,tag,W,spp,f0,f1=a[0],a[1],*map(int,a[2:6]); kv=dict(x.split('=',1) for x in a[6:]); V=dict(VIEWS[name]); Q=RIDES[name]; what=kv.get('what','world'); H=W*716//1280; MO=OUT+f'mo/{tag}/'; os.makedirs(MO,exist_ok=True); PRE=dict(world='w',mast='m',seat='s',tint='t',sky='k',rest='r',sunny='u',train='v',bare='b',mirror='q',panes='p')[what]
reset(); cycles(W,H,spp,threads=4,adaptive=float(kv.get('ad',.03))); SUN=daylight(az=float(V.get('sun',152)),el=float(V.get('el',37)),view=float(V.get('sky',90)),up=V.get('up',(6.,1.6))); t0=time.time(); s=bpy.context.scene; r=s.render; OWN=Q['k']
F=[int(q) for q in kv['only'].split(',')] if 'only' in kv else [f for f in range(f0,f1) if (f-f0)%int(kv.get('step',5))==0]; F=[f for f in F if not os.path.exists(MO+f'{PRE}{f:04d}.exr')]
def exr(depth='16'):
    im=r.image_settings
    if hasattr(im,'media_type'): im.media_type='MULTI_LAYER_IMAGE'
    im.file_format='OPEN_EXR_MULTILAYER'; im.color_depth=depth; im.exr_codec='ZIP'; v=s.view_layers[0]; v.use_pass_mist=True; v.use_pass_z=True; v.use_pass_object_index=True; mark_water(); s.world.mist_settings.start=0; s.world.mist_settings.depth=60000; s.world.mist_settings.falloff='LINEAR'; r.film_transparent=True
def look(f): e,y,p,dc=ridecam(name,f); y,p=math.radians(y),math.radians(p); d=Vector((math.sin(y)*math.cos(p),math.cos(y)*math.cos(p),math.sin(p))); return Matrix.Translation(Vector(e))@d.to_track_quat('-Z','Y').to_matrix().to_4x4()
e0,y0,p0,dc0=ridecam(name,Q['still']); near_=what in('world','seat','rest','train','bare','mirror'); inside=what in('seat','tint','rest','sunny','mirror','panes')
libs=[l for l in kv.get('libs',V.get('libs','via,cliff,water')).split(',') if l and l!='train']
if near_ and kv.get('bare')!='1':
    landscape(near=True,vil='vil' in libs)
    if kv.get('cover')!='0': cover(kv.get('cover','ride_'+name if os.path.exists(G+f'view_ride_{name}.npz') else name))
    for l in libs:
        if l=='water': place('water'); instancer('stream_stones',np.load(G+'water.npz')['stones'],load_coll('plants',('stones',))['stones'])
        elif l in('alp','vil'): houses(l)
        else: place(l); l=='cliff' and plugs()
elif what=='mast': place('via')
def cut(o,keep):
    """leaves only the faces whose middle meets a condition"""
    me=o.data; n=len(me.vertices); v=np.empty(n*3,np.float32); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); m=np.array(o.matrix_world); w=v@m[:3,:3].T+m[:3,3]; np_=len(me.polygons); ls=np.empty(np_,np.int32); lt=np.empty(np_,np.int32); me.polygons.foreach_get('loop_start',ls); me.polygons.foreach_get('loop_total',lt); vi=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',vi)
    c=np.add.reduceat(w[vi],ls)/lt[:,None]; k=keep(c); import bmesh; b=bmesh.new(); b.from_mesh(me); b.faces.ensure_lookup_table(); bmesh.ops.delete(b,geom=[b.faces[i] for i in np.flatnonzero(~k)],context='FACES'); b.to_mesh(me); b.free(); me.update(); print(o.name,'faces kept',int(k.sum()),'of',np_)
axis=rail(np.arange(-20,330,.5))[0]
from scipy.spatial import cKDTree; AX=cKDTree(axis)
def overhead(c): r_=AX.query(c[:,:2])[0]; return ((c[:,2]>RZ+2.)&(r_<3.3))|((r_>2.33)&(r_<3.0)&(c[:,2]>RZ-.6))                           # also what hangs on the masts
TR=[o for o in s.objects if o.type=='MESH' and o.name.split('.')[0]=='track']; assert TR or what in('tint','sky','sunny','panes'),'track not found'
bpy.context.view_layer.update()
for o in TR:
    if what in('world','train','bare'): cut(o,lambda c:~overhead(c))
    if what=='mast': cut(o,overhead)
RAILS=[o for o in s.objects if o.name.startswith('railing')]
for o in RAILS: o.visible_camera=what=='mast'                                                                                   # it runs past between camera and train; its shadow stays in the land
if what=='mast':
    for o in s.objects:
        if o.type not in('CAMERA','LIGHT') and o not in TR+RAILS: o.hide_render=True
# ---------------------------------------------------------------- the camera and the train that go together
c=camera(e0,(e0[0]+math.sin(math.radians(y0)),e0[1]+math.cos(math.radians(y0)),e0[2]),fov=V['fov'],fstop=V.get('fstop') if inside else None,focus=V.get('focus')); c.rotation_mode='QUATERNION'; UPD=[]; T=[]
D=lambda f:V['d']+Q['v']*(f-Q['still'])                                                                                      # place of the locomotive
if near_ and what!='bare' or what in('tint','sunny','panes'):
    T=train(D(Q['still']),eye=tuple(e0),near=float(kv.get('near',V.get('near',12.))),plan=V.get('plan'),people=not(what in('world','mirror','panes') and name in('window','fly')),crew=[int(q) for q in kv['crew'].split(',')] if 'crew' in kv else None,cab=(.84,.12) if name=='fly' else None); own=T[1+OWN]          # nobody can be seen in these two: only the shadow of the coaches counts, or their panes
    if what=='world' and name=='coach':
        for o in[own,*own.children_recursive]: o.hide_render=True                                                             # its place in the picture is taken by the layer "seat"
    if what=='world' and name in('window','fly'):
        for q in T:
            for o in[q,*q.children_recursive]: o.visible_camera=False                                                         # only the shadow of the train is needed
    if inside and name=='coach':
        for i,q in enumerate(T):
            if i!=1+OWN:
                for o in[q,*q.children_recursive]: o.hide_render=True
if T:                                                                                  # numbers for the composer: 5 goes with the camera; in the coach every person has a number of their own
    who=sorted(k for k in PP if '/pp/' in k[0])
    for k,c_ in PP.items():
        for o in c_.all_objects: o.pass_index=20+who.index(k) if inside and k in who else 5 if what=='world' else o.pass_index
    if inside: open(MO+'who.txt','w').write('\n'.join(f'{20+i} {k[1]}' for i,k in enumerate(who)))
if V.get('extra') and inside: exec(V['extra'])
if V.get('land') and what in('world','bare') and kv.get('bare')!='1': e=tuple(e0); exec(V['land'])
if what=='tint':                                                                       # white all round, no lamps, no mirror images: what is left is what the panes let through
    for o in s.objects:
        if o.type=='LIGHT': o.hide_render=True
    t=s.world.node_tree; t.nodes.clear(); b_=t.nodes.new('ShaderNodeBackground'); b_.inputs[0].default_value=(1,1,1,1); t.links.new(t.nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray'],b_.inputs[1]); t.links.new(b_.outputs[0],t.nodes.new('ShaderNodeOutputWorld').inputs[0]); s.cycles.max_bounces=0; s.cycles.use_denoising=False
    for m in bpy.data.materials:
        if m.node_tree and 'glass' in m.name:
            for n in m.node_tree.nodes:
                if n.type in('BSDF_GLOSSY','BSDF_ANISOTROPIC','BSDF_DIFFUSE'): n.inputs['Color'].default_value=(0,0,0,1)
        elif m.node_tree:
            for n in m.node_tree.nodes:
                if n.type=='EMISSION': n.inputs['Strength'].default_value=0.
if what=='sky':                                                                        # the whole sky the ride passes, unrolled
    c.data.type='PANO'; c.data.panorama_type='EQUIRECTANGULAR'; c.data.latitude_min,c.data.latitude_max=math.radians(-15),math.radians(75); c.data.longitude_min,c.data.longitude_max=math.radians(-100),math.radians(100); W=int(kv.get('skyw',6000)); H=W*9//20; r.resolution_x,r.resolution_y=W,H; c.matrix_world=Matrix.Translation(Vector(e0))@Vector((0,1,0)).to_track_quat('-Z','Y').to_matrix().to_4x4(); s.cycles.samples=8; s.cycles.use_denoising=False; s.cycles.use_adaptive_sampling=False
    for o in s.objects:
        if o.type not in('CAMERA','LIGHT'): o.hide_render=True
if what=='train':                                                                      # the land lights the train and is mirrored in it, the camera does not see it
    tr={o for q in T for o in[q,*q.children_recursive]}
    for o in s.objects:
        if o.type not in('CAMERA','LIGHT') and o not in tr: o.visible_camera=False
if what in('seat','rest'):
    tr={o for q in T for o in[q,*q.children_recursive]}
    for o in s.objects:
        if o.type not in('CAMERA','LIGHT') and o not in tr: o.is_holdout=True
if what=='sunny':                                                                      # the sun alone: no sky, no lamps
    t=s.world.node_tree; t.nodes.clear(); b_=t.nodes.new('ShaderNodeBackground'); b_.inputs[0].default_value=(0,0,0,1); t.links.new(b_.outputs[0],t.nodes.new('ShaderNodeOutputWorld').inputs[0])
    for m in bpy.data.materials:
        for n in(m.node_tree.nodes if m.node_tree else []):
            if n.type=='EMISSION': n.inputs['Strength'].default_value=0.
            if n.type=='BSDF_PRINCIPLED' and 'Emission Strength' in n.inputs: n.inputs['Emission Strength'].default_value=0.
    for o in bpy.data.objects:
        if o.type=='LIGHT' and o.data.type!='SUN': o.hide_render=True
PANES=[m for m in bpy.data.materials if m.node_tree and m.name.split('.')[0] in('side_glass','roof_glass')]
if what in('rest','sunny') and name=='window':                                         # what the outer side of the panes mirrors comes from the layer "mirror"
    for m in PANES:
        t=m.node_tree; lp=t.nodes.new('ShaderNodeLightPath'); ge=t.nodes.new('ShaderNodeNewGeometry')
        def ma(op,a,b): n=t.nodes.new('ShaderNodeMath'); n.operation=op; [t.links.new(q,n.inputs[i]) if hasattr(q,'links') else setattr(n.inputs[i],'default_value',q) for i,q in enumerate((a,b))]; return n.outputs[0]
        first=ma('MULTIPLY',ma('MULTIPLY',lp.outputs['Is Camera Ray'],ma('LESS_THAN',lp.outputs['Transparent Depth'],.5)),ma('SUBTRACT',1.,ge.outputs['Backfacing'])); c_=ma('SUBTRACT',1.,first)
        for n in t.nodes:
            if n.type in('BSDF_GLOSSY','BSDF_ANISOTROPIC'): t.links.new(c_,n.inputs['Color'])
if what=='mirror':
    tr={o for q in T for o in[q,*q.children_recursive]}; blk,t=material('nothing'); t.surf(t('Emission',{'Color':(0,0,0,1),'Strength':0.}))
    for o in s.objects:
        if o.type not in('CAMERA','LIGHT') and o not in tr: o.visible_camera=False
    for o in bpy.data.objects:
        if o.type=='LIGHT' and o.data.type!='SUN': o.hide_render=True
    own_={me for k,c_ in PP.items() for me in(o.data for o in c_.all_objects) if hasattr(me,'materials')}|{o.data for o in tr if hasattr(o.data,'materials')}
    for m in PANES:
        t=m.node_tree
        for n in t.nodes:
            if n.type=='BSDF_TRANSPARENT' or n.type=='BSDF_DIFFUSE': n.inputs['Color'].default_value=(0,0,0,1); [t.links.remove(l) for l in list(n.inputs['Color'].links)]
    for me in own_:
        for i,m in enumerate(me.materials):
            if m not in PANES: me.materials[i]=blk
    s.cycles.max_bounces=3; s.cycles.diffuse_bounces=1; print('mirror: panes',[m.name for m in PANES],'meshes made black',len(own_))
if what=='panes':                                                                      # white where the camera meets the outer side of a pane first, black elsewhere
    t=s.world.node_tree; t.nodes.clear(); b_=t.nodes.new('ShaderNodeBackground'); b_.inputs[0].default_value=(0,0,0,1); t.links.new(b_.outputs[0],t.nodes.new('ShaderNodeOutputWorld').inputs[0]); s.cycles.max_bounces=0; s.cycles.use_denoising=False; s.cycles.use_adaptive_sampling=False
    for o in bpy.data.objects:
        if o.type=='LIGHT': o.hide_render=True
    blk,t=material('nothing'); t.surf(t('Emission',{'Color':(0,0,0,1),'Strength':0.})); wht,t=material('pane'); g_=t('NewGeometry'); f_=t('Math',{0:1.,1:g_.outputs['Backfacing']}); f_.operation='SUBTRACT'; t.surf(t('Emission',{'Color':(1,1,1,1),'Strength':f_}))
    for me in {me for k,c_ in PP.items() for me in(o.data for o in c_.all_objects) if hasattr(me,'materials')}|{o.data for q in T for o in[q,*q.children_recursive] if hasattr(o.data,'materials')}:
        for i,m in enumerate(me.materials): me.materials[i]=wht if m in PANES else blk
if what=='rest':                                                                       # a box round the coach that only the sun notices
    s.world.cycles.sampling_method='NONE'; me=bpy.data.meshes.new('hood'); x_,y_,z0_,z1_=1.75,9.9,.2,4.6; me.from_pydata([(a_*x_,b_*y_,h_) for h_ in(z0_,z1_) for a_,b_ in((-1,-1),(1,-1),(1,1),(-1,1))],[],[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]);  m,t=material('hood'); t.surf(t('BsdfDiffuse',{'Color':(0,0,0,1)})); me.materials.append(m)
    for w_ in(T[1:] if name=='window' else[own]):
        o=bpy.data.objects.new('hood',me); s.collection.objects.link(o); o.parent=w_
        for q in('camera','diffuse','glossy','transmission','volume_scatter'): setattr(o,'visible_'+q,False)
MOV=([(c,look)] if what!='sky' else [])+[(q,(lambda f,k=k:pose(D(f)-(0 if k==0 else 15.9+18.9*(k-1)),3.10 if k==0 else 6.5))) for k,q in enumerate(T)]
s.cycles_curves.shape='RIBBONS'; light_images(); exr()
if what in('world','bare') and os.path.exists(MO+'mask.png') and kv.get('mask')!='0':                                                    # what the own coach hides anyway costs no time
    im=bpy.data.images.load(MO+'mask.png'); im.colorspace_settings.name='Non-Color'; k=math.tan(math.radians(V['fov']/2)); m,t=material('card'); x=t('TexImage'); x.image=im; x.interpolation='Closest'; x.extension='EXTEND'; t.surf(t('MixShader',{0:x.outputs[0],1:t('BsdfTransparent',{'Color':(1,1,1,1)}),2:t('Holdout')})); z=.35; me=bpy.data.meshes.new('card'); h_=k*H/W; me.from_pydata([(-k*z,-h_*z,-z),(k*z,-h_*z,-z),(k*z,h_*z,-z),(-k*z,h_*z,-z)],[],[(0,1,2,3)]); uv=me.uv_layers.new(); [setattr(uv.data[i],'uv',q) for i,q in enumerate(((0,0),(1,0),(1,1),(0,1)))]; me.materials.append(m); o=bpy.data.objects.new('card',me); s.collection.objects.link(o); o.parent=c
    for q in('diffuse','glossy','transmission','volume_scatter','shadow'): setattr(o,'visible_'+q,False)
for o,fn in MOV:
    o.rotation_mode='QUATERNION'; q0=None
    for f in sorted({g for f in F for g in(f-1,f,f+1)}):
        o.matrix_world=fn(f); q=o.rotation_quaternion.copy()
        if q0 is not None and q0.dot(q)<0: q.negate(); o.rotation_quaternion=q
        q0=q; o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)
    for fc in(o.animation_data.action.layers[0].strips[0].channelbag(o.animation_data.action_slot).fcurves if hasattr(o.animation_data.action,'layers') and o.animation_data.action.layers else o.animation_data.action.fcurves):
        for kp in fc.keyframe_points: kp.interpolation='LINEAR'
r.use_motion_blur=what in('mast','mirror'); r.motion_blur_shutter=.5; r.use_persistent_data=True                    # the land gets its smear from the composer, which knows every distance
if 'region' in kv: x_=[float(q) for q in kv['region'].split(',')]; r.use_border=True; r.use_crop_to_border=False; r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=x_[0],x_[2],1-x_[3],1-x_[1]
if what in('tint','sky'): r.film_transparent=False
if kv.get('guide')=='1': s.cycles.use_guiding=True; s.cycles.use_surface_guiding=True; s.cycles.use_volume_guiding=False          # learns where the light inside the coach comes from
s.cycles.debug_use_compact_bvh=what in('world','bare','train','rest','mirror')                                            # a little slower, needs much less memory
print('SCENE ready',round(time.time()-t0,1),'pictures',len(F),flush=True)
def deck(f):
    """the part of the picture that shows the track beside and under the train, a little ahead of its nose until the next key picture"""
    e,y,p,_=ridecam(name,f); y,p=math.radians(y),math.radians(p); F_=np.array([math.sin(y)*math.cos(p),math.cos(y)*math.cos(p),math.sin(p)]); R_=np.array([math.cos(y),-math.sin(y),0.]); U_=np.cross(R_,F_); d1=D(f)+6.75; q=[]
    for d in np.linspace(d1-float(kv.get('back',60)),d1+float(kv.get('gap',7))*Q['v']+1.5,90):
        for n_ in(-2.9,0.,2.6):
            a=math.radians(TH_P)+d/R; P=np.array([CC[0]+(R-n_)*math.cos(a),CC[1]+(R-n_)*math.sin(a),RZ-.6 if abs(n_)>1.6 else RZ])-np.asarray(e,float); z=float(P@F_)
            if z>.8: k=.5/math.tan(math.radians(V['fov']/2)); u,v=.5+k*float(P@R_)/z,.5-k*W/H*float(P@U_)/z; -.6<u<1.6 and -.6<v<1.6 and q.append((u,v))
    q=np.array(q) if q else np.zeros((1,2)); a,b=np.clip(q.min(0)-.015,0,1),np.clip(q.max(0)+.015,0,1); return a[0],a[1],max(b[0],a[0]+.01),max(b[1],a[1]+.01)
for f in F:
    if what=='bare' and 'region' not in kv: x_=deck(f); r.use_border=True; r.use_crop_to_border=False; r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=x_[0],x_[2],1-x_[3],1-x_[1]; print('part',[round(float(q),3) for q in x_],flush=True)
    t=time.time(); s.frame_set(f); s.cycles.seed=f; r.filepath=MO+f'tmp_{PRE}{f:04d}.exr'; bpy.ops.render.render(write_still=True); os.replace(MO+f'tmp_{PRE}{f:04d}.exr',MO+f'{PRE}{f:04d}.exr'); print(f'FRAME {f} {what} {time.time()-t:.1f}s',flush=True)
    if os.path.exists(OUT+'yield'): print('YIELD',flush=True); os._exit(75)
os._exit(0)
