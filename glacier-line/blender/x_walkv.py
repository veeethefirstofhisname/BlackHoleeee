"""points of the walkers at rest, for the in-between pictures: lib/walk/wN.blend -> geo/walkv/wN.npz (v, i, w: up to four bones a point)"""
import sys,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import bpy,numpy as np
B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/'; os.makedirs(B+'geo/walkv',exist_ok=True)
for n in [f'w{i}' for i in range(8)]:
    q=np.load(f'{B}lib/walk/{n}.npz')
    with bpy.data.libraries.load(f'{B}lib/walk/{n}.blend',link=False) as (a,b): b.collections=[c for c in a.collections if c==n]
    V,I,W=[],[],[]; g=np.random.default_rng(1)
    for o in b.collections[0].objects:
        k=o.name if o.name+'|i' in q.files else o.name.rsplit('.',1)[0]
        if o.type!='MESH' or 'eyelash' in o.name or 'high-poly' in o.name: continue
        m=len(o.data.vertices); v=np.empty(m*3,np.float32); o.data.vertices.foreach_get('co',v); v=v.reshape(-1,3); i,w=q[k+'|i'],q[k+'|w']; r=g.permutation(m)[:9000]; i4,w4=np.zeros((len(r),4),np.int16),np.zeros((len(r),4),np.float32); i4[:,:i.shape[1]]=i[r]; w4[:,:w.shape[1]]=w[r]; V.append(v[r]); I.append(i4); W.append(w4)
    np.savez_compressed(f'{B}geo/walkv/{n}.npz',v=np.concatenate(V),i=np.concatenate(I),w=np.concatenate(W)); print(n,sum(len(v) for v in V),'points'); bpy.data.collections.remove(b.collections[0])
