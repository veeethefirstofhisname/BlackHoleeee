"""a finished garment lies plain where a small point or a ragged fold is left; the underlayer goes deeper there. The rest of the person stays as it is.
blender -b -t 1 -P py/even.py -- person part_of_the_garment_name x,y,z,radius [x,y,z,radius ...] [out=folder] [near=.2]   (places on the garment as it is, in metres)"""
import sys,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
import scipy.sparse as S
from scipy.sparse.linalg import spsolve
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from cast import sticks_out,underlayer
cov=lambda o:(lambda v:(o.data.vertices.foreach_get('co',v),v.reshape(-1,3))[1])(np.empty(len(o.data.vertices)*3))
nor=lambda o:(lambda v:(o.data.vertices.foreach_get('normal',v),v.reshape(-1,3))[1])(np.empty(len(o.data.vertices)*3))
def edges(me): e=np.empty(len(me.edges)*2,np.int64); me.edges.foreach_get('vertices',e); return e.reshape(-1,2)
def bump(v,e,n):
    """how far each point stands out of the plane of its neighbours, mm"""
    N=len(v); A=S.coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(N,N)).tocsr(); return ((v-(A@v)/np.maximum(np.asarray(A.sum(1)).ravel(),1)[:,None])*n).sum(1)*1000
def lap(o):
    """second differences over the flat pattern of the cloth (its place in the texture), so that the weave and the stripes run evenly afterwards"""
    me=o.data; me.calc_loop_triangles(); T=np.array([t.vertices[:] for t in me.loop_triangles]); LT=np.array([t.loops[:] for t in me.loop_triangles]); uv=np.empty(len(me.loops)*2,np.float32); me.uv_layers[0].data.foreach_get('uv',uv); u=uv.reshape(-1,2).astype(float)[LT]; N=len(me.vertices); I=[];J=[];W=[]
    v=cov(o)[T]; sc=np.median(np.linalg.norm(v[:,1]-v[:,0],axis=1)/np.maximum(np.linalg.norm(u[:,1]-u[:,0],axis=1),1e-9)); u=u*sc; a2=np.abs((u[:,1,0]-u[:,0,0])*(u[:,2,1]-u[:,0,1])-(u[:,1,1]-u[:,0,1])*(u[:,2,0]-u[:,0,0])); m=np.zeros(N); [np.add.at(m,T[:,q],a2/6) for q in range(3)]
    for q in range(3): i,j=T[:,(q+1)%3],T[:,(q+2)%3]; p=u[:,(q+1)%3]-u[:,q]; r=u[:,(q+2)%3]-u[:,q]; c=np.clip((p*r).sum(1)/np.maximum(a2,1e-10),-.2,8.)/2; I+=[i,j]; J+=[j,i]; W+=[c,c]
    A=S.coo_matrix((np.concatenate(W),(np.concatenate(I),np.concatenate(J))),(N,N)).tocsr(); A.data=np.maximum(A.data,1e-3); L=A-S.diags(np.asarray(A.sum(1)).ravel()); return (S.diags(1/np.sqrt(np.maximum(m,np.median(m)*.02)))@L).tocsr()
def plain_patch(o,c,R,near=.2):
    """the points within R of c get the smoothest shape that continues the cloth around them (value and slope at the border stay)"""
    me=o.data; v=cov(o); n=nor(o); e=edges(me); N=len(v); A=S.coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(N,N)).tocsr(); i0=int(np.linalg.norm(v-c,axis=1).argmin()); m=n[np.linalg.norm(v-v[i0],axis=1)<R*.6]; m=(m[(m@n[i0])>0]).mean(0); m/=np.linalg.norm(m)
    ok=(np.linalg.norm(v-v[i0],axis=1)<R)&(n@m>near); I=np.zeros(N,bool); I[i0]=True          # only what hangs together with the middle
    while True:
        J=(A@I>0)&ok
        if (J|I).sum()==I.sum(): break
        I|=J
    L=lap(o); k=np.nonzero(I)[0]; b=np.nonzero(~I)[0]; LI=L[:,k]; Q=(LI.T@LI).tocsc(); r=-(LI.T@(L[:,b]@v[b])); w=v.copy(); w[k]=np.stack([spsolve(Q,r[:,i]) for i in range(3)],1); h0=bump(v,e,n)[k]; me.vertices.foreach_set('co',w.ravel()); me.update(); h1=bump(w,e,nor(o))[k]
    print(f'   {len(k)} points around {v[i0].round(3)}, bumps {np.abs(h0).max():.1f} -> {np.abs(h1).max():.1f} mm, moved up to {np.linalg.norm(w-v,axis=1).max()*1000:.1f} mm'); return k
def follow(body,o,old,places):
    """the underlayer moves with the cloth that lies on it. old: (points, triangles) of the cloth before"""
    P,F=old; w=cov(o); T=BVHTree.FromPolygons([tuple(p) for p in P],[tuple(t) for t in F]); v=cov(body); tk=np.empty(len(v),np.float32); body.data.attributes['trunk'].data.foreach_get('value',tk); z=np.zeros(len(v),bool); D=np.zeros_like(v); D_=w[:len(P)]-P
    for x in places: z|=np.linalg.norm(v-np.array(x[:3]),axis=1)<x[3]+.06
    for i in np.nonzero(z&(tk>.02))[0]:
        l,u,f,d=T.find_nearest(Vector(v[i]),.06)
        if l is None: continue
        q=P[F[f]]; b=np.linalg.lstsq(np.r_[q.T,[[1,1,1]]],np.r_[np.array(l),1],rcond=None)[0]; D[i]=(D_[F[f]]*b[:,None]).sum(0)
    body.data.vertices.foreach_set('co',(v+D).ravel()); body.data.update(); print('   underlayer follows by up to',round(np.linalg.norm(D,axis=1).max()*1000,1),'mm')
def tris(o): o.data.calc_loop_triangles(); return cov(o),np.array([t.vertices[:] for t in o.data.loop_triangles])
def under(body,gar,places,deep=.005,rounds=6):
    """the underlayer around the changed places goes below the cloth, until nothing of it is left in front"""
    v=cov(body); tk=np.empty(len(v),np.float32); body.data.attributes['trunk'].data.foreach_get('value',tk); T=[BVHTree.FromPolygons([tuple(p) for p in cov(g)],[tuple(f.vertices) for f in g.data.polygons]) for g in gar]; z=np.zeros(len(v),bool); m=0
    for x in places: z|=np.linalg.norm(v-np.array(x[:3]),axis=1)<x[3]+.05
    for _ in range(rounds):
        n=nor(body); c=0
        for i in np.nonzero(z&(tk>.02))[0]:
            p=Vector(v[i]); q=min((t.find_nearest(p,.06) for t in T),key=lambda r:r[3] if r[3] is not None else 9.)
            if q[0] is None: continue
            s=(p-q[0]).dot(q[1])
            if s>-.0035 and (s>.5*q[3] or q[3]<.0036) and q[1].dot(Vector(n[i]))>0: v[i]=np.array(q[0])-np.array(q[1])*deep; c+=1
        body.data.vertices.foreach_set('co',v.ravel()); body.data.update(); m+=c
        if not c: break
    print('   underlayer put deeper, steps',m,'left',c)
    clear(body,gar,z&(tk>.02))
def clear(body,gar,z,rounds=40,deep=.010):
    """no face of the underlayer may cross a face of the clothes: the exact test. What crosses is smoothed together with its neighbours and laid deeper under the cloth it faces"""
    F=[tuple(f.vertices) for f in body.data.polygons]; T=[BVHTree.FromPolygons([tuple(p) for p in cov(g)],[tuple(f.vertices) for f in g.data.polygons]) for g in gar]; e=edges(body.data); N=len(z); A=S.coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(N,N)).tocsr(); dg=np.maximum(np.asarray(A.sum(1)).ravel(),1)[:,None]; first=None; v=cov(body); n0=nor(body)
    for _ in range(12): n0=A@n0/dg
    n0/=np.maximum(np.linalg.norm(n0,axis=1,keepdims=True),1e-9)
    def cross(v): K=BVHTree.FromPolygons([tuple(p) for p in v],F); return np.unique([q for t in T for i,_ in K.overlap(t) for q in F[i]]).astype(int)
    def front(p,n):
        """the nearest cloth in front of the point (or just behind it), along the smoothed direction of the body"""
        r=[]
        for t in T:
            h,u,_,d=t.ray_cast(Vector(p-n*.05),Vector(n),.12)
            while h is not None and u.dot(Vector(n))<.1:
                o=h; h,u,_,d=t.ray_cast(h+Vector(n)*1e-4,Vector(n),.12)
            if h is not None: r.append((np.array(h)-p)@n)
        return min(r,key=abs) if r else None
    for r in range(rounds):
        k=cross(v); k=k[z[k]]; first=len(k) if first is None else first
        if not len(k): break
        m=np.zeros(N); m[k]=1
        for _ in range(3): m=((A@m+m)>0).astype(float)
        m=(m>0)&z
        for _ in range(4): w=A@v/dg; v[m]=w[m]
        for i in np.nonzero(m)[0]:
            d=front(v[i],n0[i])
            if d is not None and d<deep: v[i]-=n0[i]*(deep-d)
    body.data.vertices.foreach_set('co',v.ravel()); body.data.update(); k=cross(v); k=k[z[k]]; print('   underlayer points on faces that cross the clothes',first,'->',len(k),'after',r,'steps',v[k][:4].round(3).tolist()); return len(k)
if __name__=='__main__':
    a=[q for q in args() if '=' not in q]; kv=dict(q.split('=') for q in args() if '=' in q); name,part=a[0],a[1]; reset(); P=ROOT+f'lib/pp/{name}.blend'
    with bpy.data.libraries.load(P,link=False) as (s,d): d.collections=[name,name+'f']
    C,CF=d.collections; o=next(q for q in C.objects if q.type=='MESH' and part in q.name); body=next(q for q in C.objects if q.name.startswith(name+'_skin_f')); print(name,o.name); old=tris(o)
    for q in a[2:]: x=[float(t) for t in q.split(',')]; plain_patch(o,np.array(x[:3]),x[3],float(kv.get('near',.2)))
    gar=[q for q in C.objects if q.type=='MESH' and q.name.startswith(name+'.') and any(t in q.name for t in('sweater','suit','shirt','polo','dress','pants','jeans','blouse','jacket'))]; follow(body,o,old,[[float(t) for t in q.split(',')] for q in a[2:]]); under(body,gar,[[float(t) for t in q.split(',')] for q in a[2:]]); r=sticks_out(body,gar); print('   underlayer outside the clothes',r); assert r[0]<=12,'the body comes through the clothes'
    mi=np.empty(len(body.data.polygons),np.int32); body.data.polygons.foreach_get('material_index',mi); assert (mi==1).sum()>1500 and body.data.materials[1].name.startswith('underlayer'),'underlayer missing on '+name
    t=ROOT+kv.get('out','lib/pp')+f'/{name}.blend'; os.makedirs(os.path.dirname(t),exist_ok=True); bpy.data.libraries.write(t+'.new',{C,CF},fake_user=True); os.replace(t+'.new',t); print('SAVED',t,flush=True)
