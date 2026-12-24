"""a piece of clothing from close by, without the head: blender -b -t 2 -P py/t_cloth.py -- person out.jpg azimuth elevation [z= x= y= dist= folder=lib/pp px=700]"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
a=args(); n,out,az,el=a[0],a[1],math.radians(float(a[2])),math.radians(float(a[3])); kv=dict(x.split('=') for x in a[4:]); reset(); px=int(kv.get('px',700)); cycles(px,px,int(kv.get('spp',40)),threads=2,adaptive=.03)
with bpy.data.libraries.load(ROOT+kv.get('folder','lib/pp')+f'/{n}.blend',link=False) as (s,d): d.collections=[n]
C=d.collections[0]; bpy.context.scene.collection.children.link(C); [bpy.data.objects.remove(o,do_unlink=True) for o in list(C.objects) if o.name.startswith(('strands_','beard_','arm_'))]
c=np.array([float(kv.get('x',0)),float(kv.get('y',-.07)),float(kv.get('z',.92))]); e=c+np.array([math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)])*float(kv.get('dist',1.1)); camera(tuple(e),tuple(c),fov=24.)
w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.55,.68,.85,1); w.node_tree.nodes['Background'].inputs[1].default_value=.5
s=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN')); s.data.energy=3.; s.data.angle=.01; s.rotation_euler=(math.radians(52),0,math.radians(float(kv.get('sun',55)))); bpy.context.scene.collection.objects.link(s)
bpy.context.scene.render.image_settings.file_format='JPEG'; bpy.context.scene.render.filepath=ROOT+out; bpy.ops.render.render(write_still=True); print('LOOKED',flush=True)
