"""exact test over finished people: does any face of the underlayer cross a face of the clothes? blender -b -P py/crosscheck.py -- p00 p01 ... [folder=lib/pp]"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from even import *
kv=dict(q.split('=') for q in args() if '=' in q)
for name in [q for q in args() if '=' not in q]:
    reset(); P=ROOT+kv.get('folder','lib/pp')+f'/{name}.blend'
    with bpy.data.libraries.load(P,link=False) as (s,d): d.collections=[name]
    C=d.collections[0]; body=next(q for q in C.objects if q.name.startswith(name+'_skin_f')); v=cov(body); tk=np.empty(len(v),np.float32); body.data.attributes['trunk'].data.foreach_get('value',tk); F=[tuple(f.vertices) for f in body.data.polygons]; K=BVHTree.FromPolygons([tuple(p) for p in v],F); mi=np.empty(len(F),np.int32); body.data.polygons.foreach_get('material_index',mi); r=[]
    for g in C.objects:
        if g.type!='MESH' or g==body or not g.name.startswith(name+'.') or any(t in g.name for t in('hair','brow','lash','eye','teeth','tongue')): continue
        t=BVHTree.FromPolygons([tuple(p) for p in cov(g)],[tuple(f.vertices) for f in g.data.polygons]); hit={i for i,_ in K.overlap(t)}; hit=[i for i in hit if mi[i]==1]
        if not hit: continue
        c=np.array([v[list(F[i])].mean(0) for i in hit]); r.append((g.name[4:26],len(hit),c.min(0).round(2).tolist(),c.max(0).round(2).tolist()))
    print('CROSS',name,r,flush=True)
