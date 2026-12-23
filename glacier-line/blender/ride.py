"""the camera rides with the train. What belongs to the coach stays where it is in the picture and is rendered a few times only; the world outside is rendered as key pictures, masts and wires on a layer of their own.
args: view tag width samples first last what=world|mast|seat|tint|sky [step=5 only= ad= region=x0,y0,x1,y1 libs= near=]
world: landscape, bridge and the other coaches, without the own coach (what the own coach hides is left out, mask file mask.png)
seat: the own coach and the people in it, everything outside cut out; tint: how much of each colour the panes let through
mast: masts and wires alone, on nothing"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from scene import *; from train import *; from mathutils import Matrix,Vector
a=args(); name,tag,W,spp,f0,f1=a[0],a[1],*map(int,a[2:6]); kv=dict(x.split('=',1) for x in a[6:]); V=dict(VIEWS[name]); Q=RIDES[name]; what=kv.get('what','world'); H=W*716//1280; MO=OUT+f'mo/{tag}/'; os.makedirs(MO,exist_ok=True); PRE=dict(world='w',mast='m',seat='s',tint='t',sky='k')[what]
reset(); cycles(W,H,spp,threads=4,adaptive=float(kv.get('ad',.03))); SUN=daylight(az=float(V.get('sun',152)),el=float(V.get('el',37)),view=float(V.get('sky',90)),up=V.get('up',(6.,1.6))); t0=time.time(); s=bpy.context.scene; r=s.render; OWN=Q['k']
F=[int(q) for q in kv['only'].split(',')] if 'only' in kv else [f for f in range(f0,f1) if (f-f0)%int(kv.get('step',5))==0]; F=[f for f in F if not os.path.exists(MO+f'{PRE}{f:04d}.exr')]
def exr(depth='16'):
    im=r.image_settings
    if hasattr(im,'media_type'): im.media_type='MULTI_LAYER_IMAGE'
    im.file_format='OPEN_EXR_MULTILAYER'; im.color_depth=depth; im.exr_codec='ZIP'; v=s.view_layers[0]; v.use_pass_mist=True; v.use_pass_z=True; v.use_pass_object_index=True; mark_water(); s.world.mist_settings.start=0; s.world.mist_settings.depth=60000; s.world.mist_settings.falloff='LINEAR'; r.film_transparent=True
def look(f): e,y,p,dc=ridecam(name,f); y,p=math.radians(y),math.radians(p); d=Vector((math.sin(y)*math.cos(p),math.cos(y)*math.cos(p),math.sin(p))); return Matrix.Translation(Vector(e))@d.to_track_quat('-Z','Y').to_matrix().to_4x4()
e0,y0,p0,dc0=ridecam(name,Q['still']); near_=what in('world','seat'); inside=what in('seat','tint')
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
def overhead(c): r_=AX.query(c[:,:2])[0]; return ((c[:,2]>RZ+2.)&(r_<3.3))|((r_>2.40)&(r_<3.0)&(c[:,2]>RZ-1.0)&(c[:,2]<RZ+2.1)&False)
TR=[o for o in s.objects if o.type=='MESH' and o.name.split('.')[0]=='track']; assert TR or what in('tint','sky'),'track not found'
bpy.context.view_layer.update()
for o in TR:
    if what=='world': cut(o,lambda c:~overhead(c))
    if what=='mast': cut(o,overhead)
if what=='mast':
    for o in s.objects:
        if o.type not in('CAMERA','LIGHT') and o not in TR: o.hide_render=True
# ---------------------------------------------------------------- the camera and the train that go together
c=camera(e0,(e0[0]+math.sin(math.radians(y0)),e0[1]+math.cos(math.radians(y0)),e0[2]),fov=V['fov'],fstop=V.get('fstop') if inside else None,focus=V.get('focus')); c.rotation_mode='QUATERNION'; UPD=[]; T=[]
D=lambda f:V['d']+Q['v']*(f-Q['still'])                                                                                      # place of the locomotive
if near_ or what=='tint':
    T=train(D(Q['still']),eye=tuple(e0),near=float(kv.get('near',V.get('near',12.))),plan=V.get('plan')); own=T[1+OWN]
    if what=='world' and name=='coach':
        for o in[own,*own.children_recursive]: o.hide_render=True                                                             # its place in the picture is taken by the layer "seat"
    if what=='world' and name=='window':
        for q in T:
            for o in[q,*q.children_recursive]: o.visible_camera=False                                                         # only the shadow of the train is needed
    if inside and name=='coach':
        for i,q in enumerate(T):
            if i!=1+OWN:
                for o in[q,*q.children_recursive]: o.hide_render=True
if V.get('extra') and inside: exec(V['extra'])
if what=='tint':                                                                       # white all round, no lamps, no mirror images: what is left is what the panes let through
    for o in s.objects:
        if o.type=='LIGHT': o.hide_render=True
    t=s.world.node_tree; t.nodes.clear(); b_=t.nodes.new('ShaderNodeBackground'); b_.inputs[0].default_value=(1,1,1,1); b_.inputs[1].default_value=1.; t.links.new(b_.outputs[0],t.nodes.new('ShaderNodeOutputWorld').inputs[0]); s.cycles.max_bounces=0; s.cycles.use_denoising=False
    for m in bpy.data.materials:
        if m.node_tree and 'glass' in m.name:
            for n in m.node_tree.nodes:
                if n.type in('BSDF_GLOSSY','BSDF_ANISOTROPIC','BSDF_DIFFUSE'): n.inputs['Color'].default_value=(0,0,0,1)
        elif m.node_tree:
            for n in m.node_tree.nodes:
                if n.type=='EMISSION': n.inputs['Strength'].default_value=0.
if what=='sky':                                                                        # the whole sky the ride passes, unrolled
    c.data.type='PANO'; c.data.panorama_type='EQUIRECTANGULAR'; c.data.latitude_min,c.data.latitude_max=math.radians(-15),math.radians(75); c.data.longitude_min,c.data.longitude_max=math.radians(-100),math.radians(100); W,H=6000,2700; r.resolution_x,r.resolution_y=W,H; c.matrix_world=Matrix.Translation(Vector(e0))@Vector((0,1,0)).to_track_quat('-Z','Y').to_matrix().to_4x4(); s.cycles.samples=8; s.cycles.use_denoising=False; s.cycles.use_adaptive_sampling=False
    for o in s.objects:
        if o.type not in('CAMERA','LIGHT'): o.hide_render=True
if what=='seat':
    tr={o for q in T for o in[q,*q.children_recursive]}
    for o in s.objects:
        if o.type not in('CAMERA','LIGHT') and o not in tr: o.is_holdout=True
MOV=([(c,look)] if what!='sky' else [])+[(q,(lambda f,k=k:pose(D(f)-(0 if k==0 else 15.9+18.9*(k-1)),3.10 if k==0 else 6.5))) for k,q in enumerate(T)]
s.cycles_curves.shape='RIBBONS'; light_images(); exr()
if what=='world' and os.path.exists(MO+'mask.png') and kv.get('mask')!='0':                                                    # what the own coach hides anyway costs no time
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
r.use_motion_blur=what in('world','mast'); r.motion_blur_shutter=.5; r.use_persistent_data=True
if 'region' in kv: x_=[float(q) for q in kv['region'].split(',')]; r.use_border=True; r.use_crop_to_border=False; r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=x_[0],x_[2],1-x_[3],1-x_[1]
if what in('tint','sky'): r.film_transparent=False
print('SCENE ready',round(time.time()-t0,1),'pictures',len(F),flush=True)
for f in F:
    t=time.time(); s.frame_set(f); s.cycles.seed=f; r.filepath=MO+f'tmp_{PRE}{f:04d}.exr'; bpy.ops.render.render(write_still=True); os.replace(MO+f'tmp_{PRE}{f:04d}.exr',MO+f'{PRE}{f:04d}.exr'); print(f'FRAME {f} {what} {time.time()-t:.1f}s',flush=True)
    if os.path.exists(OUT+'yield'): print('YIELD',flush=True); os._exit(75)
os._exit(0)
