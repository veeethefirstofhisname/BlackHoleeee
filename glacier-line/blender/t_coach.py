"""the own coach alone under the sky, seen as in the coach picture; quick look at seats, people and light.
blender -b -t 1 -P py/t_coach.py -- <out> <width> <samples> [view=coach region=x0,y0,x1,y1 guide=1 ev=1.3 seed=]   env COACH, PPDIR"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from scene import *; from train import *; from mats import OBJ,noise,material
a=args(); out,W,spp=a[0],int(a[1]),int(a[2]); kv=dict(x.split('=',1) for x in a[3:]); name=kv.get('view','coach'); V=VIEWS[name]; H=W*716//1280; T0=time.time()
reset(); cycles(W,H,spp,threads=int(kv.get('t',1)),adaptive=float(kv.get('ad',.02))); daylight(az=float(V.get('sun',152)),el=float(V.get('el',37)),view=float(V.get('sky',90)),up=V.get('up',(6.,1.6))); s=bpy.context.scene; r=s.render
T=train(V['d'],eye=tuple(V['eye']),near=float(kv.get('near',V.get('near',14.))),plan=V.get('plan'),crew=[2] if name=='coach' else [2,3])
if name=='coach':
    for i,q in enumerate(T):
        if i!=3:
            for o in[q,*q.children_recursive]: o.hide_render=True
exec(V.get('extra','pass'))
m,t=material('land'); P=OBJ(t); t.surf(t('BsdfDiffuse',{'Color':t.mix(t.ramp(noise(t,P,.004,6.,.6),[(.42,0),(.55,1)]),(.030,.055,.018),(.030,.16,.20))})); me=bpy.data.meshes.new('land'); q=6000.; me.from_pydata([(-q,-q,150.),(q,-q,150.),(q,q,150.),(-q,q,150.)],[],[(0,1,2,3)]); me.materials.append(m); o=bpy.data.objects.new('land',me); s.collection.objects.link(o)          # something green and blue far below, so that light also comes from there
e=np.array(V['eye'],float)
if 'at' in V: at=np.array(V['at'],float)
else: y,p=math.radians(V['yaw']),math.radians(V.get('pitch',0.)); at=e+np.array([math.sin(y)*math.cos(p),math.cos(y)*math.cos(p),math.sin(p)])
camera(tuple(e),tuple(at),fov=V['fov'],fstop=V.get('fstop'),focus=V.get('focus')); s.cycles_curves.shape='RIBBONS'; light_images()
if 'region' in kv: x_=[float(q) for q in kv['region'].split(',')]; r.use_border=True; r.use_crop_to_border=True; r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=x_[0],x_[2],1-x_[3],1-x_[1]
if kv.get('guide')=='1': s.cycles.use_guiding=True; s.cycles.use_surface_guiding=True; s.cycles.use_volume_guiding=False
s.view_settings.exposure=float(kv.get('ev',V.get('ev',.7))); s.cycles.debug_use_compact_bvh=True; print('READY',round(time.time()-T0,1),flush=True); render(OUT+out+'.jpg'); print('COACH DONE',round(time.time()-T0,1),flush=True); os._exit(0)
