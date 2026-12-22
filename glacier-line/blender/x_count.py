"""triangles per material in a library collection"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
a=args(); reset()
with bpy.data.libraries.load(ROOT+a[0],link=False) as (s,d): d.collections=[c for c in s.collections if len(a)<2 or c in a[1:]]
for C in d.collections:
    if C is None: continue
    n={}; 
    for o in C.all_objects:
        k=1; me=o.data if o.type=='MESH' else None
        if o.type=='EMPTY' and o.instance_collection:
            for q in o.instance_collection.all_objects: 
                if q.type=='MESH': n['inst:'+q.name]=n.get('inst:'+q.name,0)+sum(len(p.vertices)-2 for p in q.data.polygons)
        if me is None: continue
        ix=np.zeros(len(me.polygons),int); me.polygons.foreach_get('material_index',ix); lt=np.zeros(len(me.polygons),int); me.polygons.foreach_get('loop_total',lt); t=np.bincount(ix,lt-2)
        for i,v in enumerate(t):
            if v: m=me.materials[i].name if i<len(me.materials) and me.materials[i] else '-'; n[m]=n.get(m,0)+int(v)
    print(C.name,sum(n.values()),sorted(((int(v),k) for k,v in n.items()),reverse=True)[:14])
