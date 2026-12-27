"""every mesh of one library in full detail with all its layers, and the place of every copy. args: library.blend outdir"""
import bpy, sys, os, json, time, numpy as np
a=sys.argv[sys.argv.index('--')+1:]; lib,out=a[0],a[1]; os.makedirs(out,exist_ok=True); t0=time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
with bpy.data.libraries.load(lib,link=False) as (src,dst): dst.collections=list(src.collections)
kids={c.name for p in bpy.data.collections for c in p.children}; top=[c for c in bpy.data.collections if c.name not in kids]; TY={'FLOAT':('value',1,np.float32),'INT':('value',1,np.int32),'BOOLEAN':('value',1,bool),'FLOAT_VECTOR':('vector',3,np.float32),'FLOAT2':('vector',2,np.float32),'FLOAT_COLOR':('color',4,np.float32),'BYTE_COLOR':('color',4,np.float32),'INT8':('value',1,np.int32)}
done={}; places=[]; tris=0; shown=0
def dump(o,key,dg):
    me=bpy.data.meshes.new_from_object(o,preserve_all_data_layers=True,depsgraph=dg)
    if me is None or not len(me.polygons): return None
    me.calc_loop_triangles(); n=len(me.vertices); nl=len(me.loops); nt=len(me.loop_triangles); g=lambda src,k,c,t: (lambda z:(src.foreach_get(k,z),z)[1])(np.zeros(c,t))
    d=dict(v=g(me.vertices,'co',n*3,np.float32).reshape(-1,3),lv=g(me.loops,'vertex_index',nl,np.int32),t=g(me.loop_triangles,'loops',nt*3,np.int32).reshape(-1,3),tm=g(me.loop_triangles,'material_index',nt,np.int32).astype(np.int16),n=(g(me.corner_normals,'vector',nl*3,np.float32).reshape(-1,3)*32767).round().astype(np.int16))
    meta=dict(name=o.name,data=o.original.data.name,verts=n,corners=nl,tri=nt,mats=[(s.material.name if s.material else None) for s in o.original.material_slots] or [m.name if m else None for m in me.materials],layers=[])
    for x in me.attributes:
        if x.name.startswith('.') or x.name in('position','material_index','sharp_edge','sharp_face','custom_normal') or x.data_type not in TY or x.domain not in('POINT','CORNER','FACE') or not len(x.data): continue
        k,c,t=TY[x.data_type]; z=np.zeros(len(x.data)*c,t); x.data.foreach_get(k,z); d['a_%d'%len(meta['layers'])]=z.reshape(-1,c) if c>1 else z; meta['layers'].append((x.name,x.domain,x.data_type))
    f='%04d.npz'%len(done); np.savez_compressed(os.path.join(out,f),**d); bpy.data.meshes.remove(me); meta['file']=f; return meta
for c in top:
    S.collection.children.link(c); dg=bpy.context.evaluated_depsgraph_get(); dg.update()
    for q in dg.object_instances:
        o=q.object
        if o.type not in('MESH','CURVE','FONT','SURFACE'): continue
        key=o.original.name+('|'+o.data.name if q.is_instance else '')
        if key not in done: done[key]=dump(o,key,dg)
        if done[key] is None: continue
        tris+=done[key]['tri']; shown+=1; places.append((c.name,key,[round(float(x),6) for r in q.matrix_world for x in r][:12],bool(q.is_instance),q.parent.original.name if q.is_instance and q.parent else None,int(q.random_id),bool(o.original.hide_render)))
    S.collection.children.unlink(c)
json.dump(dict(lib=lib,meshes=done,places=places),open(os.path.join(out,'index.json'),'w'))
print('DUMP',os.path.basename(lib),'meshes',sum(v is not None for v in done.values()),'copies',shown,'triangles %.2f M in the models, %.2f M shown'%(sum(v['tri'] for v in done.values() if v)/1e6,tris/1e6),round(time.time()-t0,1),'s',flush=True)
