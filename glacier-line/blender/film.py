"""the train comes out of the tunnel and crosses the bridge, with true motion blur.
args: tag width samples first last step [v=metres per frame d0=start plate=samples part=box ad=noise back=1]
The empty valley is rendered once (plate); every frame then only holds the part of the picture around the train."""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from scene import *; from train import *; from mathutils import Matrix
a=args(); tag,W,spp,f0,f1,st=a[0],*map(int,a[1:6]); kv=dict(x.split('=') for x in a[6:]); VEL=float(kv.get('v',.60)); D0=float(kv.get('d0',-7.)); V=VIEWS['hero']; os.makedirs(OUT+'film',exist_ok=True); H=W*716//1280
reset(); cycles(W,H,spp,threads=4,adaptive=float(kv.get('ad',.05))); daylight(az=V['sun'],el=V.get('el',37),view=V.get('sky',90),up=V.get('up',(6.,1.6))); t0=time.time(); landscape(); e=list(V['eye']); y,p=math.radians(V['yaw']),math.radians(V['pitch']); c=camera(e,(e[0]+math.sin(y)*math.cos(p),e[1]+math.cos(y)*math.cos(p),e[2]+math.sin(p)),fov=V['fov'],fstop=V['fstop'],focus=V['focus']); cover('hero')
for l in('via','cliff'): place(l)
plugs()
place('water'); instancer('stream_stones',np.load(G+'water.npz')['stones'],load_coll('plants',('stones',))['stones']); houses('alp'); [leantree(*q) for q in LENS]; folk(HIKE,e); from bank import wallfoot; wallfoot(); bpy.context.scene.cycles_curves.shape='RIBBONS'
light_images()
s=bpy.context.scene; s.render.use_persistent_data=True; r=s.render
def bbox(d0):
    """picture frame around the visible vehicles, with room for shadow and blur"""
    bpy.context.view_layer.update(); M=np.array(c.matrix_world.inverted()); f=.5/math.tan(c.data.angle_x/2); P=[]
    for i in range(9):
        d,h,L=(d0,3.1,6.6) if i==0 else (d0-15.9-18.9*(i-1),6.5,9.6)
        if d+L<-2 or d-L>172: continue
        m=np.array(pose(d,h))
        for yy in np.linspace(-L,L,7):
            if d+yy<-4: continue
            for x in(-2.9,1.6):
                for z in(-1.0,5.6): q=M@(m@np.array([x,yy,z,1.])); 
                if q[2]<-1.2: P.append((.5+q[0]/-q[2]*f,.5+q[1]/-q[2]*f*W/H))
            for x in(-1.6,1.6):
                for z in(-1.0,5.6):
                    q=M@(m@np.array([x,yy,z,1.]))
                    if q[2]<-1.2: P.append((.5+q[0]/-q[2]*f,.5+q[1]/-q[2]*f*W/H))
    if not P: return None
    P=np.array(P); m_=14/W; return max(0,P[:,0].min()-m_),max(0,P[:,1].min()-m_*2),min(1,P[:,0].max()+m_),min(1,P[:,1].max()+m_*2)
if 'plate' in kv:                                                                    # the empty valley, whole picture
    s.cycles.samples=int(kv['plate']); s.cycles.adaptive_threshold=.02; passes(OUT+f'film/{tag}_plate.exr'); os.path.exists(OUT+f'film/{tag}_sky.exr') or sky_only(OUT+f'film/{tag}_sky.exr'); s.cycles.samples=spp; s.cycles.adaptive_threshold=float(kv.get('ad',.05)); print('PLATE done',round(time.time()-t0,1),flush=True)
if 'part' in kv:                                                                     # only a piece of the empty valley again: x0,y0,x1,y1 as parts of the picture, from the top left
    x0,y0,x1,y1=(float(q) for q in kv['part'].split(',')); r.use_border=True; r.use_crop_to_border=True; r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=x0,x1,1-y1,1-y0; s.cycles.samples=64; s.cycles.adaptive_threshold=.02; passes(OUT+f'film/{tag}_part.exr'); s.cycles.samples=spp; s.cycles.adaptive_threshold=float(kv.get('ad',.05)); print('PART done',round(time.time()-t0,1),flush=True)
T=train(D0,eye=(e[0],e[1],e[2]),near=0.1)
from mathutils import Vector
for o in T: o.rotation_mode='QUATERNION'
def put(d0):
    T[0].matrix_world=pose(d0,3.10); d=d0-15.9
    for k in range(1,len(T)): T[k].matrix_world=pose(d,6.5); d-=18.9
for f in range(f0-1,f1+2):                                                           # one key per frame, so the shutter sees the wheels roll on between two pictures
    put(D0+VEL*f)
    for o in T: o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)
r.use_motion_blur=True; r.motion_blur_shutter=.5
print('SCENE ready',round(time.time()-t0,1),flush=True); v=s.view_layers[0]; v.use_pass_mist=True; v.use_pass_z=True; s.world.mist_settings.start=0; s.world.mist_settings.depth=60000; s.world.mist_settings.falloff='LINEAR'; r.film_transparent=True; im=r.image_settings
if hasattr(im,'media_type'): im.media_type='MULTI_LAYER_IMAGE'
im.file_format='OPEN_EXR_MULTILAYER'; im.color_depth='16'; im.exr_codec='ZIP'
def order(n0,n1):
    """every fourth picture first, then every second, then the rest: the film can be looked at early"""
    L=[]
    for q,o in((4,3),(4,1),(2,0)): L+=[f for f in range(n1-1,n0-1,-1) if f%q==o]
    return L
for f in (order(f0,f1) if 'prog' in kv else range(f0,f1,st) if 'back' not in kv else range(f1-1,f0-1,-st)):      # back=1: the near, slow frames first
    fn=OUT+f'film/{tag}_{f:04d}.exr'
    if os.path.exists(fn): continue
    d0=D0+VEL*f; s.frame_set(f)
    b=bbox(d0)
    if b is None: continue
    r.use_border=True; r.use_crop_to_border=True; r.border_min_x,r.border_min_y,r.border_max_x,r.border_max_y=b; r.filepath=fn; t=time.time(); s.cycles.seed=f; bpy.ops.render.render(write_still=True); np.save(OUT+f'film/{tag}_{f:04d}.npy',np.array([d0,*b])); print(f'FRAME {f} d {d0:.1f} box {np.round(b,3).tolist()} {time.time()-t:.1f}s',flush=True)
