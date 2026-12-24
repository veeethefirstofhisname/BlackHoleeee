"""shirt cuffs that poke through the sleeve of the jacket go back inside it, never into the wrist. blender -b -t 1 -P py/cuffs.py -- names... [from=lib/pp] [out=lib/pp_new] [look=1]"""
import sys,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from even import *
from scipy.sparse.csgraph import connected_components
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def mid(o,g):
    i=o.vertex_groups[g].index; w=np.array([sum(q.weight for q in v.groups if q.group==i) for v in o.data.vertices]); return (cov(o)*w[:,None]).sum(0)/w.sum()
def tree_of(v,T): return BVHTree.FromPolygons(v.tolist(),T.tolist())
def hits(t,a,u,far):
    """all distances at which a ray from a along u meets the surface"""
    H=[]; o=Vector(a); u=Vector(u); s=0.
    while len(H)<12:
        l,n,i,d=t.ray_cast(o,u,far-s)
        if l is None: break
        s+=d; H.append((s,n.dot(u))); s+=2e-5; o=l+u*2e-5
        if s>=far: break
    return H
def cuffs(body,g,gap=.0022,look=False):
    v=cov(g); e=edges(g.data); N=len(v); k,l=connected_components(S.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(N,N)),False); size=np.bincount(l); big=size.argmax(); T=tris(g)[1]; TS=tree_of(v,T[l[T[:,0]]==big]); sk=cov(body); TB=tree_of(sk,tris(body)[1]); done=0; w=v.copy()
    for s in 'LR':
        c=mid(body,'wrist.'+s); f=mid(body,'lowerarm02.'+s); d=(c-f)/np.linalg.norm(c-f); near=[i for i in range(k) if i!=big and size[i]<900 and np.linalg.norm(v[l==i].mean(0)-c)<.09]
        for i in near:
            ix=np.nonzero(l==i)[0]; q=v[ix]; t=(q-c)@d
            if np.ptp(t)<.04: continue                                              # a button
            a=c+t[:,None]*d; r=q-a; R=np.linalg.norm(r,axis=1); u=r/R[:,None]; sl=np.full(len(ix),9.); bo=np.zeros(len(ix))
            for j in range(len(ix)):
                h=hits(TS,a[j],u[j],.10); sl[j]=min([x for x,_ in h],default=9.); b=hits(TB,a[j],u[j],.06); bo[j]=max([x for x,_ in b],default=0.)
            cov_=sl<9; out=cov_&(R>sl-.0006); print(f'   cuff {s}: {len(ix)} points, {int(cov_.sum())} under the sleeve, {int(out.sum())} come through, by at most {float((R-sl)[cov_].max()*1000) if cov_.any() else 0:.1f} mm; sleeve over the skin {float((sl-bo)[cov_].min()*1000) if cov_.any() else 0:.1f} mm at least, {float(np.median((sl-bo)[cov_])*1000) if cov_.any() else 0:.1f} usually; cuff thickness of the ring {float(np.ptp(t)*1000):.0f} mm',flush=True)
            tc=T[l[T[:,0]]==i]; X=len(tree_of(v,tc).overlap(TS)); print('      triangles that cross the sleeve',X,flush=True)
            if look or not(out.any() or X): continue
            lo=bo+.0008; new=np.where(cov_,np.minimum(R,sl-gap),R); tight=cov_&(new<lo); new=np.maximum(new,np.where(cov_,np.minimum(lo,R),R*0)); dR=new-R
            # the ring stays smooth: what one point gives way, its neighbours give too, less with distance, and never outwards
            ee=e[(l[e[:,0]]==i)]; pos=np.full(N,-1); pos[ix]=np.arange(len(ix)); A=S.coo_matrix((np.ones(2*len(ee)),(np.r_[pos[ee[:,0]],pos[ee[:,1]]],np.r_[pos[ee[:,1]],pos[ee[:,0]]])),(len(ix),)*2).tocsr(); A=S.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A; D=dR.copy()
            for _ in range(8): D=np.minimum(dR,A@D*.9)
            w[ix]=a+u*np.maximum(R+D,np.minimum(lo,R))[:,None]; done+=1; print('      moved in by at most mm',round(float(-D.min()*1000),1),'too tight at',int(tight.sum()),flush=True)
    if done: g.data.vertices.foreach_set('co',w.ravel().astype(np.float32)); g.data.update()
    return done
if __name__=='__main__':
    kv=dict(q.split('=') for q in args() if '=' in q); src,out=kv.get('from','lib/pp'),kv.get('out','lib/pp_new')
    for name in [q for q in args() if '=' not in q]:
        reset()
        with bpy.data.libraries.load(ROOT+src+f'/{name}.blend',link=False) as (s,d): d.collections=[c for c in(name,name+'f') if c in s.collections]
        C=d.collections[0]; body=next(q for q in C.objects if q.name.startswith(name+'_skin_f')); G=[q for q in C.objects if q.type=='MESH' and q.name.startswith(name+'.') and 'suit' in q.name and q.name.endswith('_f')]; print('==',name,[g.name for g in G],flush=True)
        n=sum(cuffs(body,g,look='look' in kv) for g in G)
        if n and 'look' not in kv:
            for g in G: cuffs(body,g,look=True)
            mi=np.empty(len(body.data.polygons),np.int32); body.data.polygons.foreach_get('material_index',mi); assert (mi==1).sum()>1500 and body.data.materials[1].name.startswith('underlayer'),'underlayer missing on '+name
            r=sticks_out(body,G); assert r[0]<=12,'the body comes through the clothes of '+name
            t=ROOT+out+f'/{name}.blend'; bpy.data.libraries.write(t+'.new',set(d.collections),fake_user=True); os.replace(t+'.new',t); print('SAVED',name,flush=True)
