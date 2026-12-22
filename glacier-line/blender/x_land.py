"""terrain and the lake village as library collections, for the export"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from scene import *
reset(); landscape(near=True,vil=True); L={}
for n,names in(('x_near',('near',)),('x_far',('front','vilfar','apron')),('x_alps',('alps',))):
    c=bpy.data.collections.new(n); bpy.context.scene.collection.children.link(c); L[n]=c
    for o in list(bpy.data.objects):
        if o.type=='MESH' and o.name.split('.')[0] in names:
            for q in list(o.users_collection): q.objects.unlink(o)
            c.objects.link(o)
print({n:[(o.name,len(o.data.polygons)) for o in c.objects] for n,c in L.items()}); bpy.ops.wm.save_as_mainfile(filepath=ROOT+'lib/x_land.blend',compress=False)
