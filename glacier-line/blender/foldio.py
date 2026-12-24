"""takes the clothes of a walker out for the cloth run (folds.py) and puts the finished ones back.
blender -b -t 1 -P py/foldio.py -- out w3 namuhekam_male_polo_shir cortu_cargo_pants    |    -- in w3 [to=lib/walk_new]"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
import shutil
a=[q for q in args() if '=' not in q]; kv=dict(q.split('=') for q in args() if '=' in q); how,name=a[:2]; TO=kv.get('to','lib/walk_new'); GC=ROOT+'geo/cloth/'
reset(); Q=dict(np.load(ROOT+f'lib/walk/{name}.npz'))
with bpy.data.libraries.load(ROOT+f'lib/walk/{name}.blend',link=False) as (s,d): d.collections=[c for c in s.collections if c==name]
C=d.collections[0]; key=lambda o:o.name if o.name+'|i' in Q else o.name.rsplit('.',1)[0]
def get(o):
    me=o.data; v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); me.calc_loop_triangles(); t=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('vertices',t); l=np.empty(len(t),np.int32); me.loop_triangles.foreach_get('loops',l); uv=np.empty(len(me.loops)*2); me.uv_layers[0].data.foreach_get('uv',uv); r=dict(v=v.reshape(-1,3),t=t.reshape(-1,3),uv=uv.reshape(-1,2)[l].reshape(-1,3,2)); r['i'],r['w']=Q[key(o)+'|i'],Q[key(o)+'|w']
    for q in me.attributes:
        if q.name in('cloth','free') and q.domain=='POINT' and q.data_type=='FLOAT': x=np.empty(len(me.vertices),np.float32); q.data.foreach_get('value',x); r['at_'+q.name]=x
        elif q.name=='cloth' and q.domain=='CORNER': x=np.empty(len(me.loops)*3,np.float32); q.data.foreach_get('vector',x); r['co_cloth']=x.reshape(-1,3)[l].reshape(-1,3,3)
        elif q.name in('cloth','free'): print('attribute',q.name,q.domain,q.data_type)
    return r
if how=='out':
    for w in a[2:]:
        o=next(q for q in C.objects if q.type=='MESH' and w in q.name); r=get(o); sh=next(q for q in C.objects if q.type=='MESH' and 'shoes' in q.name); k=get(sh); np.savez(GC+f'{name}_{w}.npz',**r,D=Q['D'],bn=Q['bn'],S=Q['S'],obj=key(o),shoe_v=k['v'],shoe_t=k['t'],shoe_i=k['i'],shoe_w=k['w']); print('OUT',name,key(o),len(r['v']),'points',len(r['t']),'triangles',[q for q in r if q.startswith(('at_','co_'))],flush=True)
else:
    import glob; done=[]
    for p in sorted(glob.glob(GC+f'{name}_*_done.npz')):
        r=np.load(p); o=next(q for q in C.objects if key(q)==str(r['obj'])); old=o.data; me=bpy.data.meshes.new(old.name); me.from_pydata(r['v'].tolist(),[],r['t'].tolist()); me.validate(); assert len(me.polygons)==len(r['t']) and len(me.vertices)==len(r['v']); u=me.uv_layers.new(name=old.uv_layers[0].name); u.data.foreach_set('uv',r['uv'].reshape(-1).astype(np.float32)); me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
        for k in r.files:
            if k.startswith('at_'): z=me.attributes.new(k[3:],'FLOAT','POINT'); z.data.foreach_set('value',r[k].astype(np.float32))
            if k.startswith('co_'): z=me.attributes.new(k[3:],'FLOAT_VECTOR','CORNER'); z.data.foreach_set('vector',r[k].reshape(-1).astype(np.float32))
        for m in old.materials: me.materials.append(m)
        o.data=me; me.update(); k=key(o); Q[k+'|i'],Q[k+'|w'],Q[k+'|f']=r['i'],r['w'],r['f']; done.append(k); print('IN',name,k,len(r['v']),'points, folds up to',round(float(np.abs(r['f']).max())*1000,1),'mm',flush=True)
    full=[o for o in C.objects if o.type=='MESH' and any(m and m.name.startswith('underlayer') for m in o.data.materials)]; assert full,'no underlayer'
    for o in full: mi=np.empty(len(o.data.polygons),np.int32); o.data.polygons.foreach_get('material_index',mi); u=[i for i,m in enumerate(o.data.materials) if m and m.name.startswith('underlayer')][0]; print('underlayer',int((mi==u).sum()),'of',len(mi)); assert (mi==u).sum()>200
    os.makedirs(ROOT+TO,exist_ok=True); t=ROOT+TO+f'/{name}'; np.savez(t+'.npz',**Q); bpy.data.libraries.write(t+'.new.blend',{C},fake_user=True); os.replace(t+'.new.blend',t+'.blend'); print('SAVED',t,os.path.getsize(t+'.blend'),flush=True)
os._exit(0)
