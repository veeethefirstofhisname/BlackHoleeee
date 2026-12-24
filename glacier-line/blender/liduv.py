"""where the rims of the lids lie in the skin picture: for one person, saves the places as numbers"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from mats import *
n=args()[0]; reset()
with bpy.data.libraries.load(ROOT+f'lib/pp/{n}.blend',link=False) as (x,y): y.collections=[n]
c=y.collections[0]; O=list(c.all_objects); eye=[o for o in O if o.type=='MESH' and 'high-poly' in o.name][0]; skin=[o for o in O if o.type=='MESH' and o.name.split('.')[0].endswith('_skin_f')][0]
print('slot 0',skin.data.materials[0].name,[q.image.name for q in skin.data.materials[0].node_tree.nodes if q.type=='TEX_IMAGE' and q.image],'uv',[u.name for u in skin.data.uv_layers],'eye mats',[m.name for m in eye.data.materials],'lash',[(o.name,[m.name for m in o.data.materials],[q.image.name for q in o.data.materials[0].node_tree.nodes if q.type=='TEX_IMAGE' and q.image]) for o in O if 'eyelash' in o.name])
def pts(o): v=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',v); return v.reshape(-1,3)@np.array(o.matrix_world)[:3,:3].T+np.array(o.matrix_world)[:3,3]
E,S=pts(eye),pts(skin); mid=E.mean(0); me=skin.data; uv=np.empty(len(me.loops)*2,np.float32); me.uv_layers[0].data.foreach_get('uv',uv); uv=uv.reshape(-1,2); li=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',li); out={}
for k,s in(('L',1),('R',-1)):
    P=E[(E[:,0]-mid[0])*s>0]; c0=(P.min(0)+P.max(0))/2; r=np.median(np.linalg.norm(P-c0,axis=1)); d=np.linalg.norm(S-c0,axis=1); near=(d<r+.0045); out[k+'_uv']=uv[near[li]]; out[k+'_d']=(d[li]-r)[near[li]]; out[k+'_z']=(S[li]-c0)[near[li]]; print(k,'centre',c0.round(4),'radius',round(float(r),4),'corners',int(near[li].sum()))
np.savez(OUT+'hd/liduv.npz',**out); sys.stdout.flush(); os._exit(0)
