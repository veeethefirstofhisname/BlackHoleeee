"""brings the walkers of lib/walk to life: loads one, then poses it for any moment of its step"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
import bpy
WHO_=dict(w0='p06',w1='p14',w2='p12',w3='p13',w4='p16',w5='p05',w6='p10',w7='p02')          # whose skin it is, see complexion.py
class Walker:
    def __init__(s,name,coll,tag=''):
        if not os.path.exists(f'{ROOT}lib/walk/{name}.npz') or not os.path.exists(f'{ROOT}lib/walk/{name}.blend'): print('STAND-IN for',name); name='w0'
        q=np.load(f'{ROOT}lib/walk/{name}.npz'); s.D=q['D']; s.S=float(q['S']); s.part=[]
        with bpy.data.libraries.load(f'{ROOT}lib/walk/{name}.blend',link=False) as (a,b): b.collections=[n for n in a.collections if n==name]
        s.C=bpy.data.collections.new('walk_'+name+tag); coll.children.link(s.C); src=b.collections[0]; from complexion import renew; renew(src,{o.name.split('.')[0].split('_skin_f')[0]:WHO_[name] for o in src.objects if '_skin_f' in o.name}); s.root=bpy.data.objects.new('root_'+name+tag,None); s.C.objects.link(s.root)
        for o in list(src.objects):
            if 'armhair' in o.name: src.objects.unlink(o); bpy.data.objects.remove(o,do_unlink=True); continue               # it hung on the head, not on the arms
            n=o.name; k=n if n+'|i' in q.files else n.rsplit('.',1)[0]; s.C.objects.link(o); src.objects.unlink(o); o.parent=s.root; at='co' if o.type=='MESH' else None
            m=len(o.data.vertices) if at else len(o.data.points); v=np.empty(m*3,np.float32); (o.data.vertices.foreach_get('co',v) if at else o.data.attributes['position'].data.foreach_get('vector',v)); s.part.append((o,np.c_[v.reshape(-1,3),np.ones(m,np.float32)],q[k+'|i'],q[k+'|w']))
        bpy.data.collections.remove(src)
    def pose(s,d):
        """d: metres walked"""
        f=(d/s.S)%1.*len(s.D); i=int(f); w=f-i; D=s.D[i%len(s.D)]*(1-w)+s.D[(i+1)%len(s.D)]*w
        for o,v,I,Q in s.part:
            if I.shape[1]==1 and (I==I[0]).all(): x=v@D[I[0,0]].T
            else:
                x=np.zeros((len(v),3),np.float32)
                for k in range(I.shape[1]): x+=np.einsum('nij,nj->ni',D[I[:,k]],v)*Q[:,k,None]
            if o.type=='MESH': o.data.vertices.foreach_set('co',x.ravel()); o.data.update()
            else: o.data.attributes['position'].data.foreach_set('vector',x.ravel()); o.data.update_tag()
