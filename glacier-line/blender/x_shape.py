"""the shapes of the locomotive and a coach as triangles in their own frame, for pictures between two rendered ones (geo/shape.npz: v0,t0 locomotive, v1,t1 coach; the window panes come last, n0,n1 = triangles before them)"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
def shape(path,name,least=.0):
    reset()
    with bpy.data.libraries.load(ROOT+path,link=False) as (a,b): b.collections=[name]
    o=bpy.data.objects.new('c',None); o.instance_type='COLLECTION'; o.instance_collection=b.collections[0]; bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); V=[];T=[];K=[];n=0; N={}
    for i in dg.object_instances:
        q=i.object
        if q.type!='MESH': continue
        me=q.to_mesh(); me.calc_loop_triangles(); v=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); M=np.array(i.matrix_world); v=v@M[:3,:3].T+M[:3,3]; t=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('vertices',t); t=t.reshape(-1,3); q.to_mesh_clear()
        if not len(t): continue
        p=v[t]; k=(p.max(1)-p.min(1)).max(1)>least; t=t[k]; N[q.name]=N.get(q.name,0)+int(k.sum())
        if len(t): u,j=np.unique(t,return_inverse=True); V.append(v[u]); T.append(j.reshape(-1,3).astype(np.int32)+n); K.append(np.full(len(t),q.name.startswith('pane'))); n+=len(u)
    V=np.concatenate(V).astype(np.float32); T=np.concatenate(T).astype(np.int32); K=np.concatenate(K); T=np.concatenate([T[~K],T[K]]); K=int((~K).sum()); print(name,'glass',len(T)-K,len(V),'points',len(T),'triangles',V.min(0).round(2),V.max(0).round(2),flush=True)
    for k,q in sorted(N.items(),key=lambda x:-x[1])[:8]: print('  ',k,q,flush=True)
    return V,T,K
v0,t0,n0=shape('lib/loco.blend','loco'); v1,t1,n1=shape('lib/coach_light.blend','coach'); np.savez(G+'shape.npz',v0=v0,t0=t0,v1=v1,t1=t1,n0=n0,n1=n1); print('SAVED',flush=True)
