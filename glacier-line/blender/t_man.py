import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from mats import *
from mathutils import Vector
# close look at one person: name out w h fov cam(x,y,z) at(x,y,z) spp [seat] [lib folder]
a=args(); reset(); n=a[0]; lib=kv_=dict(q.split('=') for q in a if '=' in q).get('lib',ROOT+'lib/pp'); W,H=int(a[2]),int(a[3]); E=[float(v) for v in a[5].split(',')]; T=[float(v) for v in a[6].split(',')]
with bpy.data.libraries.load(f'{lib}/{n}.blend',link=False) as (x,y): y.collections=[n]
c=y.collections[0]; o=bpy.data.objects.new('i',None); o.instance_type='COLLECTION'; o.instance_collection=c; bpy.context.scene.collection.objects.link(o)
if 'seat' in a:
    seat=plain('s',(.10,.14,.30),.8)
    for loc,sc in(((0,.0,.21),(.47,.50,.42)),((0,.26,.62),(.47,.12,1.1))): bpy.ops.mesh.primitive_cube_add(size=1,location=loc); q=bpy.context.object; q.scale=sc; q.data.materials.append(seat)
g=plain('w',(.30,.31,.28),.9); bpy.ops.mesh.primitive_plane_add(size=30,location=(0,0,0)); bpy.context.object.data.materials.append(g)
if 'skin=new' in a: from complexion import renew; renew(c)
if 'side=1' in a:                                                                    # lit like inside the coach: daylight from the window on the far side, a dim room on the near side
    for loc,sc,cl in(((2.6,-.2,1.2),(.02,4,2.4),(.30,.30,.29)),((0,-.2,2.35),(2.7,4,.02),(.55,.54,.50)),((-.2,1.9,1.2),(2.6,.02,2.4),(.40,.40,.38))): bpy.ops.mesh.primitive_cube_add(size=1,location=loc); q=bpy.context.object; q.scale=sc; q.data.materials.append(plain('room%d'%(loc[0]*10),cl,.8))
s=cycles(W,H,int(a[7]),threads=int(dict(q.split('=') for q in a if '=' in q).get('t',2))); s.cycles_curves.shape='RIBBONS'; world(az=float(dict(q.split('=') for q in a if '=' in q).get('az',222))); camera(E,T,fov=float(a[4])); render(OUT+a[1]+'.jpg')
