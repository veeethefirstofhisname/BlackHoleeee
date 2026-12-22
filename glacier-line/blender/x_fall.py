"""the waterfall as thin ribbons, for the export: every strand turned towards the bridge camera"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
from layout import VIEWS
reset(); q=np.load(ROOT+'geo/water.npz')['fall']; print('fall',q.shape); g=np.random.default_rng(2); q=q[g.permutation(len(q))[:2400],::3]; E=np.array(VIEWS['hero']['eye'],float); n,k=q.shape[:2]; P=q[...,:3]; t=np.gradient(P,axis=1); s=np.cross(t,E-P); s/=np.linalg.norm(s,axis=-1,keepdims=True)+1e-9
w=(g.uniform(.05,.12,(n,1))*np.sin(np.linspace(.35,np.pi-.12,k))[None])[...,None]; V=np.stack([P-s*w,P+s*w],2).reshape(-1,3); i=(np.arange(n)[:,None]*k*2+np.arange(k-1)[None]*2).ravel(); F=np.stack([i,i+1,i+3,i+2],1)
me=bpy.data.meshes.new('waterfall'); me.from_pydata(np.round(V*256)/256,[],F.tolist()); o=bpy.data.objects.new('waterfall',me); bpy.context.scene.collection.objects.link(o)
c=me.color_attributes.new('Col','BYTE_COLOR','POINT'); b=np.repeat(g.uniform(.62,.92,n),k*2)[:,None]*np.array([.94,.98,1.]); c.data.foreach_set('color',np.c_[b,np.ones(len(b))].ravel().astype(np.float32)); me.color_attributes.active_color=c
m=bpy.data.materials.new('GL_solid_04'); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']; a=m.node_tree.nodes.new('ShaderNodeVertexColor'); a.layer_name='Col'; m.node_tree.links.new(a.outputs[0],p.inputs['Base Color']); p.inputs['Roughness'].default_value=.4; me.materials.append(m)
o.select_set(True); bpy.context.view_layer.objects.active=o; f=ROOT+'unreal/models/waterfall.glb'; bpy.ops.export_scene.gltf(filepath=f,export_format='GLB',use_selection=True,export_normals=False,export_texcoords=False,export_vertex_color='ACTIVE',export_yup=True); print('GLB',os.path.getsize(f)//1024,'KB faces',len(F))
