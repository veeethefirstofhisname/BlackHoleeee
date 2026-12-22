"""spruces for the export: near ones with cut-out twigs, far ones as plain shapes. args: out folder"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
out=args()[0]; T=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/unreal/tex/'; reset()
with bpy.data.libraries.load(ROOT+'lib/trees.blend',link=False) as (s,d): d.collections=['spruce_near','spruce_far']
N,F=d.collections; [bpy.context.scene.collection.children.link(c) for c in(N,F)]
def tx(name,img,alpha=False):
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; p=t.nodes['Principled BSDF']; i=t.nodes.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(T+img); t.links.new(i.outputs[0],p.inputs['Base Color']); p.inputs['Roughness'].default_value=.65 if alpha else .9
    if alpha: k=t.nodes.new('ShaderNodeMath'); k.operation='GREATER_THAN'; k.inputs[1].default_value=.38; t.links.new(i.outputs[1],k.inputs[0]); t.links.new(k.outputs[0],p.inputs['Alpha']); m.use_backface_culling=False
    return m
TW,BK=tx('TX_twig','twig.png',True),tx('TX_bark','bark.jpg')
def vc(name,rough=.8):
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; p=t.nodes['Principled BSDF']; c=t.nodes.new('ShaderNodeVertexColor'); c.layer_name='Col'; t.links.new(c.outputs[0],p.inputs['Base Color']); p.inputs['Roughness'].default_value=rough; m.use_backface_culling=False; return m
LF,BV=vc('GL_leaf_06'),vc('GL_solid_10')
def go(o,file,mats,colour=None):
    me=o.data; mi=np.zeros(len(me.polygons),np.int32); me.polygons.foreach_get('material_index',mi); me.materials.clear(); [me.materials.append(m) for m in mats]; me.polygons.foreach_set('material_index',mi)
    if colour is not None:
        tip=np.zeros(len(me.vertices),np.float32); me.attributes['tip'].data.foreach_get('value',tip); ix=np.zeros(len(me.polygons),int); me.polygons.foreach_get('material_index',ix); bark=np.zeros(len(me.vertices),bool); vi=np.zeros(len(me.loops),int); me.loops.foreach_get('vertex_index',vi); lt=np.zeros(len(me.polygons),int); me.polygons.foreach_get('loop_total',lt); bark[vi[np.repeat(ix==1,lt)]]=True; c=np.array(colour)*(1+.7*tip[:,None]**1.6); c=np.where(bark[:,None],(.10,.075,.055),c); a=me.color_attributes.new('Col','BYTE_COLOR','POINT'); a.data.foreach_set('color',np.c_[c,np.ones(len(c))].astype(np.float32).ravel()); me.color_attributes.active_color=a
    for at in list(me.attributes):
        if at.name=='tip': me.attributes.remove(at)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o; o.location=(0,0,0); f=f'{out}/{file}.glb'
    bpy.ops.export_scene.gltf(filepath=f,export_format='GLB',use_selection=True,export_normals=True,export_texcoords=colour is None,export_vertex_color='NONE' if colour is None else 'ACTIVE',export_animations=False,export_image_format='AUTO'); print('GLB',file,sum(len(p.vertices)-2 for p in me.polygons),'triangles',os.path.getsize(f)//1024,'KB')
G=[(.052,.074,.022),(.062,.080,.022),(.074,.085,.021),(.045,.064,.021),(.085,.090,.020),(.058,.078,.022)]
for i,o in enumerate(sorted(N.objects,key=lambda q:q.name)[:6]): go(o,f'spruce_near_{i+1}',[TW,BK])
for i,o in enumerate(sorted(F.objects,key=lambda q:q.name)[:6]): go(o,f'spruce_{i+1}',[LF,BV],G[i])
