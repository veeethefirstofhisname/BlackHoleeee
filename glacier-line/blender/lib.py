import sys; sys.path.append(__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/venv/lib/python3.13/site-packages')
import bpy,numpy as np,math,os,time
ROOT=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/'
A=ROOT+'assets/'; G=ROOT+'geo/'; OUT=ROOT+'out/'
def args(): return sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene
    s.unit_settings.system='METRIC'; return s
def cycles(w=960,h=540,spp=32,denoise=True,bounces=(6,3,4,4,24),threads=0,clamp=6.0,adaptive=0.02):
    s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles; c.device='CPU'
    c.samples=spp; c.use_adaptive_sampling=adaptive>0; c.adaptive_threshold=adaptive; c.use_denoising=denoise
    if denoise: c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'; c.denoising_prefilter='ACCURATE'
    c.max_bounces,c.diffuse_bounces,c.glossy_bounces,c.transmission_bounces,c.transparent_max_bounces=bounces
    c.sample_clamp_indirect=clamp; c.caustics_reflective=False; c.caustics_refractive=False; c.blur_glossy=.5
    c.use_light_tree=True
    s.render.resolution_x=w; s.render.resolution_y=h; s.render.resolution_percentage=100
    s.render.use_persistent_data=False
    if os.environ.get('TX','1')=='1':                                                        # textures are read in tiles, only as sharp as the picture needs
        os.makedirs(ROOT+'assets/tx',exist_ok=True); bpy.context.preferences.filepaths.texture_cache_directory=ROOT+'assets/tx'; s.render.use_texture_cache=True; s.render.use_auto_generate_texture_cache=True
    if threads: s.render.threads_mode='FIXED'; s.render.threads=threads
    s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'
    return s
def sun_of(path):
    """direction angles of the sun inside a sky capture"""
    im=bpy.data.images.load(path,check_existing=True); w,h=im.size
    k=max(1,w//2048); a=np.empty(w*h*4,np.float32); im.pixels.foreach_get(a); a=a.reshape(h,w,4)[...,:3].sum(-1)
    i=np.unravel_index(np.argmax(a),a.shape); th=(0.5-(i[1]+.5)/w)*2*math.pi; el=((i[0]+.5)/h-.5)*math.pi
    return th,el
SUNS={}
def world(hdri='kloofendal_48d_partly_cloudy_puresky',az=200,strength=1.0,res='8k'):
    """az: compass bearing the sun should stand at (0=N=+Y, 90=E=+X)"""
    p=f'{A}hdris/{hdri}/{hdri}_{res}.exr'; f=ROOT+'geo/suns.txt'
    d=dict(l.split('=') for l in open(f).read().split()) if os.path.exists(f) else {}
    if hdri not in d:
        th,el=sun_of(p); open(f,'a').write(f'{hdri}={th:.5f},{el:.5f}\n')
    else: th,el=map(float,d[hdri].split(','))
    want=math.radians(90-az)
    w=bpy.data.worlds.new('sky'); bpy.context.scene.world=w; w.use_nodes=True; nt=w.node_tree; n=nt.nodes; n.clear()
    tc=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); e=n.new('ShaderNodeTexEnvironment'); bg=n.new('ShaderNodeBackground'); o=n.new('ShaderNodeOutputWorld')
    e.image=bpy.data.images.load(p,check_existing=True); mp.inputs['Rotation'].default_value[2]=th-want; bg.inputs[1].default_value=strength
    l=nt.links.new; l(tc.outputs['Generated'],mp.inputs[0]); l(mp.outputs[0],e.inputs[0]); l(e.outputs[0],bg.inputs[0]); l(bg.outputs[0],o.inputs[0])
    w.cycles.sampling_method='MANUAL'; w.cycles.sample_map_resolution=4096
    return el,th-want
def mesh(name,v,f=None,mat=None,smooth=True,uv=None,col=None,coll=None,attrs=None,grid=None,mats=None,mi=None):
    """v (n,3); f (m,3|4) int; grid=(ny,nx) builds quads"""
    v=np.asarray(v,np.float32).reshape(-1,3)
    if grid:
        ny,nx=grid; i=np.arange((ny-1)*(nx-1)); r,c=divmod(i,nx-1); a=r*nx+c; f=np.stack([a,a+1,a+nx+1,a+nx],1)
    f=np.asarray(f,np.int32); k=f.shape[1]; me=bpy.data.meshes.new(name)
    me.vertices.add(len(v)); me.vertices.foreach_set('co',v.ravel())
    me.loops.add(f.size); me.loops.foreach_set('vertex_index',f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,f.size,k,dtype=np.int32))
    if mi is not None: me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    me.update(calc_edges=True)
    if smooth: me.shade_smooth()
    if uv is not None:
        u=me.uv_layers.new(name='UVMap'); uv=np.asarray(uv,np.float32)
        u.uv.foreach_set('vector',(uv[f.ravel()] if len(uv)==len(v) else uv).ravel())
    if col is not None:
        c=np.asarray(col,np.float32); at=me.color_attributes.new('Col','FLOAT_COLOR','POINT'); at.data.foreach_set('color',np.concatenate([c,np.ones((len(c),1),np.float32)],1).ravel() if c.shape[1]==3 else c.ravel())
    for k2,a in (attrs or {}).items():
        a=np.asarray(a,np.float32); dom='POINT' if len(a)==len(v) else 'FACE'
        if a.ndim==1: at=me.attributes.new(k2,'FLOAT',dom); at.data.foreach_set('value',a)
        else: at=me.attributes.new(k2,'FLOAT_VECTOR',dom); at.data.foreach_set('vector',a.ravel())
    me.validate(); o=bpy.data.objects.new(name,me)
    for m in (mats or ([mat] if mat else [])): me.materials.append(m)
    (coll or bpy.context.scene.collection).objects.link(o); return o
def camera(eye,at,fov=None,lens=None,fstop=None,focus=None,name='cam',clip=(0.1,120000)):
    from mathutils import Vector
    c=bpy.data.cameras.new(name); o=bpy.data.objects.new(name,c); bpy.context.scene.collection.objects.link(o)
    o.location=eye; o.rotation_euler=(Vector(at)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    c.sensor_width=36
    if fov: c.lens=18/math.tan(math.radians(fov)/2)
    if lens: c.lens=lens
    c.clip_start,c.clip_end=clip
    if fstop: c.dof.use_dof=True; c.dof.aperture_fstop=fstop; c.dof.focus_distance=focus
    bpy.context.scene.camera=o; return o
def render(path,fmt='JPEG'):
    s=bpy.context.scene; s.render.filepath=path; s.render.image_settings.media_type='IMAGE' if hasattr(s.render.image_settings,'media_type') else None
    s.render.image_settings.file_format=fmt
    if fmt=='JPEG': s.render.image_settings.quality=92
    t=time.time(); bpy.ops.render.render(write_still=True); print(f'RENDERED {path} {time.time()-t:.1f}s',flush=True)
class NT:
    """short node builder"""
    def __init__(s,mat): mat.use_nodes=True; s.t=mat.node_tree; s.n=s.t.nodes; s.n.clear(); s.out=s.n.new('ShaderNodeOutputMaterial')
    def __call__(s,kind,_in=None,**kw):
        n=s.n.new('ShaderNode'+kind)
        for k,v in kw.items(): setattr(n,k,v)
        for k,v in (_in or {}).items():
            i=n.inputs[k]
            if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,i)
            elif isinstance(v,bpy.types.Node): s.t.links.new(v.outputs[0],i)
            else: i.default_value=v
        return n
    def surf(s,x): s.t.links.new(x if isinstance(x,bpy.types.NodeSocket) else x.outputs[0],s.out.inputs[0])
    def disp(s,x): s.t.links.new(x if isinstance(x,bpy.types.NodeSocket) else x.outputs[0],s.out.inputs[2])
    def math(s,op,a,b=None,c=None,clamp=False):
        n=s.n.new('ShaderNodeMath'); n.operation=op; n.use_clamp=clamp
        for i,v in enumerate((a,b,c)):
            if v is None: continue
            if isinstance(v,(int,float)): n.inputs[i].default_value=v
            else: s.t.links.new(v if isinstance(v,bpy.types.NodeSocket) else v.outputs[0],n.inputs[i])
        return n.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        n=s.n.new('ShaderNodeMix'); n.data_type='RGBA'; n.blend_type=mode; n.clamp_factor=True
        for k,v in ((0,f),(6,a),(7,b)):
            if isinstance(v,(int,float)): n.inputs[k].default_value=v if k==0 else (v,v,v,1)
            elif isinstance(v,(tuple,list)): n.inputs[k].default_value=tuple(v)+((1,) if len(v)==3 else ())
            else: s.t.links.new(v if isinstance(v,bpy.types.NodeSocket) else v.outputs[0],n.inputs[k])
        return n.outputs[2]
    def ramp(s,f,pts,interp='LINEAR'):
        n=s.n.new('ShaderNodeValToRGB'); e=n.color_ramp.elements; n.color_ramp.interpolation=interp
        while len(e)<len(pts): e.new(.5)
        for el,(p,c) in zip(e,pts): el.position=p; el.color=(c,c,c,1) if isinstance(c,(int,float)) else tuple(c)+((1,) if len(c)==3 else ())
        s.t.links.new(f if isinstance(f,bpy.types.NodeSocket) else f.outputs[0],n.inputs[0]); return n.outputs[0]
def material(name): m=bpy.data.materials.new(name); return m,NT(m)
