"""full list of one library for the Unreal version: every object with its size and layers, every material as a node graph. args: library.blend out.json"""
import bpy, sys, json, time, numpy as np
a=sys.argv[sys.argv.index('--')+1:]; t0=time.time(); bpy.ops.wm.open_mainfile(filepath=a[0]) if a[0].endswith('.blend') else None
BASE={p.identifier for p in bpy.types.Node.bl_rna.properties}|{'color_mapping','texture_mapping','interface','inputs','outputs'}
def val(v):
    if v is None or isinstance(v,(bool,int,str)): return v
    if isinstance(v,float): return round(v,6)
    try: return [val(x) for x in v]
    except TypeError: return str(v)
images={}; groups={}
def image(i):
    if i is None: return None
    if i.name not in images: images[i.name]=dict(path=i.filepath,size=list(i.size),space=i.colorspace_settings.name,packed=bool(i.packed_file),source=i.source)
    return i.name
def tree(nt):
    out={}
    for n in nt.nodes:
        if n.type in('FRAME','REROUTE') and n.type=='FRAME': continue
        d=dict(t=n.bl_idname); 
        if n.mute: d['mute']=True
        if n.type=='OUTPUT_MATERIAL': d['active']=n.is_active_output
        for p in n.bl_rna.properties:
            k=p.identifier
            if k in BASE or p.type=='COLLECTION': continue
            v=getattr(n,k,None)
            if p.type=='POINTER':
                if v is None: continue
                if isinstance(v,bpy.types.Image): d['image']=image(v)
                elif isinstance(v,bpy.types.ColorRamp): d['ramp']=dict(mode=v.interpolation,space=v.color_mode,stops=[[round(e.position,5),val(e.color)] for e in v.elements])
                elif isinstance(v,bpy.types.CurveMapping): d['curves']=[[[round(q.location[0],5),round(q.location[1],5),q.handle_type] for q in c.points] for c in v.curves]
                elif isinstance(v,bpy.types.NodeTree):
                    d['group']=v.name
                    if v.name not in groups: groups[v.name]=None; groups[v.name]=tree(v)
                continue
            d[k]=val(v)
        if n.type in('RGB','VALUE'): d['val']=val(n.outputs[0].default_value)
        i={}
        for s in n.inputs:
            if not s.enabled and not s.is_linked: continue
            if s.is_linked: l=s.links[0]; i[s.identifier]=dict(n=s.name,l=[l.from_node.name,l.from_socket.identifier])
            elif hasattr(s,'default_value'): i[s.identifier]=dict(n=s.name,v=val(s.default_value))
        d['i']=i; d['o']=[[s.identifier,s.name] for s in n.outputs if s.is_linked]; out[n.name]=d
    return out
obs=[]; used=set()
for o in bpy.data.objects:
    d=dict(n=o.name,t=o.type,c=[c.name for c in o.users_collection],m=[(m.name,m.type) for m in o.modifiers],inst=o.instance_collection.name if o.instance_type=='COLLECTION' and o.instance_collection else o.instance_type,mats=[s.material.name if s.material else None for s in o.material_slots],bb=[round(x,3) for x in o.dimensions])
    if o.type=='MESH':
        me=o.data; n=len(me.polygons); d.update(mesh=me.name,v=len(me.vertices),f=n,tri=len(me.loops)-2*n,uv=[u.name for u in me.uv_layers],at=[(x.name,x.domain,x.data_type) for x in me.attributes if not x.name.startswith('.') and x.name not in('position','sharp_edge','sharp_face','material_index')])
        if n and len(me.materials)>1: ix=np.zeros(n,np.int32); me.polygons.foreach_get('material_index',ix); d['per']=np.bincount(ix,minlength=len(me.materials)).tolist()
    used|={x for x in d['mats'] if x}; obs.append(d)
mats={m.name:dict(users=m.users,used=m.name in used,disp=getattr(m,'displacement_method',None),nodes=tree(m.node_tree) if m.node_tree else None) for m in bpy.data.materials}
json.dump(dict(lib=a[0],collections={c.name:[o.name for o in c.objects] for c in bpy.data.collections},objects=obs,materials=mats,groups=groups,images=images),open(a[1],'w'))
print('INV',a[0].split('/')[-1],'objects',len(obs),'triangles %.2f M'%(sum(o.get('tri',0) for o in obs)/1e6),'materials',len(mats),'used',len(used),'images',len(images),'groups',len(groups),round(time.time()-t0,1),'s',flush=True)
