"""the outer shape of the end of a coach as triangles, for the outline of the end of the train (geo/tail.npz: v in the coach's own frame, t)"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
from mathutils import Matrix
reset(); 
with bpy.data.libraries.load(ROOT+'lib/coach.blend',link=False) as (a,b): b.collections=['coach']
o=bpy.data.objects.new('c',None); o.instance_type='COLLECTION'; o.instance_collection=b.collections[0]; bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); V=[];T=[];n=0; N={}
for i in dg.object_instances:
    q=i.object
    if q.type!='MESH': continue
    me=q.to_mesh(); me.calc_loop_triangles(); v=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); M=np.array(i.matrix_world); v=v@M[:3,:3].T+M[:3,3]; t=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('vertices',t); t=t.reshape(-1,3)
    k=(v[t][:,:,1].min(1)<-2.); t=t[k]; N[q.name]=(int(k.sum()),np.round(v.min(0),2).tolist(),np.round(v.max(0),2).tolist()); q.to_mesh_clear()
    if len(t): u,j=np.unique(t,return_inverse=True); V.append(v[u]); T.append(j.reshape(-1,3)+n); n+=len(u)
V=np.concatenate(V); T=np.concatenate(T); print('tail',len(V),'points',len(T),'triangles','y',V[:,1].min(),V[:,1].max()); np.savez(G+'tail.npz',v=V,t=T)
for k,q in sorted(N.items(),key=lambda x:x[1][1][1])[:14]: print(k,q)
