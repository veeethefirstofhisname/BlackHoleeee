"""combs the strands of a finished head into locks, the way short hair really lies: neighbouring hairs run together towards the tips, small bundles join larger ones, every lock has its own bend, length and shade, and only a few stray hairs stay.
Only the hair is touched. blender -b -t 1 -P py/locks.py -- p09 [from=lib/pp out=lib/pp_new small=.0026 big=.0095 c1=.82 c2=.50 calm=.40 stray=.010 bend=.0020 cut=.16 shade=.34 rough=.25 seed=5]"""
import sys,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from even import *
from hair import curves
from scipy.spatial import cKDTree
kv=dict(q.split('=') for q in args() if '=' in q); src,out=kv.get('from','lib/pp'),kv.get('out','lib/pp_new'); F=lambda k,d:float(kv.get(k,d))
un=lambda a:a/(np.linalg.norm(a,axis=-1,keepdims=True)+1e-12); ss=lambda x:(lambda q:q*q*(3-2*q))(np.clip(x,0,1))
def poly(o):
    d=o.data; P=np.empty(len(d.points)*3,np.float32); d.position_data.foreach_get('vector',P); f=np.empty(len(d.curves)+1,np.int32); d.curve_offset_data.foreach_get('value',f); r=np.empty(len(d.points),np.float32); d.attributes['radius'].data.foreach_get('value',r); return P.reshape(-1,3).astype(np.float32),f,r
def hold(D,e):
    """beyond the end of the leading hair the shift stays as it is there"""
    m=D.shape[1]; return D[np.arange(len(D))[:,None],np.minimum(np.arange(m)[None],e[:,None]-1)]
def pick(R,cell,g):
    """one leading hair for every small cube of the scalp"""
    k=np.floor(R/cell+g.uniform(0,1,3)).astype(np.int64); h=k[:,0]*73856093^k[:,1]*19349663^k[:,2]*83492791; o=g.permutation(len(R)); return np.sort(o[np.unique(h[o],return_index=True)[1]])
def comb(P,f,g):
    e=np.diff(f); n=len(e); m=int(e.max()); X=P[f[:-1][:,None]+np.minimum(np.arange(m)[None],e[:,None]-1)]; R=X[:,0].copy(); Q=X-R[:,None]; u=np.minimum(np.arange(m)[None]/np.maximum(e[:,None]-1,1),1).astype(np.float32); d=un(X[np.arange(n),np.minimum(5,e-1)]-R); tip=un(X[np.arange(n),e-1]-R); L=np.linalg.norm(Q[np.arange(n),e-1],axis=1)
    # calm: what a hair does on its own is damped, the common flow stays
    feat=lambda c,k=1.6:np.concatenate([R/c,d*k,tip*k],1); K=cKDTree(feat(.0045)); M=np.empty_like(Q); dev=np.empty(n,np.float32)
    for a in range(0,n,6000):
        i=np.arange(a,min(a+6000,n)); nb=K.query(feat(.0045)[i],k=14)[1]; M[i]=np.median(Q[nb],axis=1); dev[i]=np.linalg.norm(Q[i,m-1]-M[i,m-1],axis=1)
    M=.5*M+.25*(np.concatenate([M[:,:1],M[:,:-1]],1)+np.concatenate([M[:,1:],M[:,-1:]],1)); M[:,0]=0
    wild=dev>np.quantile(dev,.95); keep=wild&(g.random(n)<F('stray',.010)/.05); a=np.where(keep,.62,np.where(wild,.12,F('calm',.40)))[:,None,None]; Q=M+(Q-M)*a.astype(np.float32); X=R[:,None]+Q; print('hairs',n,'points',m,'length mm',np.round(np.quantile(L,[.1,.5,.9])*1000,1),'stray',int(keep.sum()),'own way at the tip mm',round(float(np.median(dev)*1000),2),flush=True)
    free=keep[:,None,None]
    # small bundles
    G1=pick(R,F('small',.0026),g); t=cKDTree(feat(F('small',.0026),2.2)[G1]); c1=t.query(feat(F('small',.0026),2.2))[1]; D=X-X[G1[c1]]; w=(F('c1',.82)*g.uniform(.55,1.08,n)[:,None]*ss(u*1.15)**.9)[...,None]; X=X-np.where(free,0,hold(np.clip(w,0,.97)*D,np.minimum(e,e[G1[c1]])))
    # locks: whole bundles move
    R1=R[G1]; B=F('big',.0095); G2=pick(R1,B,g); f1=np.concatenate([R1/B,d[G1]*1.5,tip[G1]*1.5],1); c2=cKDTree(f1[G2]).query(f1)[1]; Y=X[G1]; e1=e[G1]; D=Y-Y[G2[c2]]; w=(F('c2',.50)*g.uniform(.5,1.15,len(G1))[:,None]*ss(np.arange(m)[None]/np.maximum(e1[:,None]-1,1))**1.1)[...,None]; S=hold(w*D,np.minimum(e1,e1[G2[c2]]))
    # every lock bends a little its own way
    mid=np.median(R,0)-[0,0,.03]; N=un(R1[G2]-mid); T=un(np.cross(N,d[G1][G2])); b=F('bend',.0020); v=(N*g.uniform(-.25,1.,len(G2))[:,None]+T*g.normal(0,.8,len(G2))[:,None])*b; v1=v[c2]+(N[c2]*g.uniform(-.3,.6,len(G1))[:,None]+T[c2]*g.normal(0,.45,len(G1))[:,None])*b*.55; s1=np.arange(m)[None]/np.maximum(e1[:,None]-1,1); S=S-v1[:,None]*(np.minimum(s1,1.15)**1.7)[...,None]; X=X-np.where(free,0,S[c1])
    # tips do not end in one line
    lk=c2[c1]; cut=F('cut',.16); q=1-cut*np.clip(g.random(len(G2))[lk]*.7+g.random(len(G1))[c1]*.3+g.random(n)*.35-.15,0,1); e2=np.maximum(3,np.round(e*q)).astype(int); e2=np.minimum(e2,e)
    lock=(g.uniform(-.5,.5,len(G2))[lk]*.65+g.uniform(-.5,.5,len(G1))[c1]*.6).astype(np.float32); print('bundles',len(G1),'hairs in each',round(n/len(G1),1),'locks',len(G2),flush=True); return X.astype(np.float32),e2,lock
def shade(mat,k,rough=None):
    """the pigment differs a little from lock to lock"""
    nt=mat.node_tree
    if any(q.type=='ATTRIBUTE' and q.attribute_name=='lock' for q in nt.nodes): return
    at=nt.nodes.new('ShaderNodeAttribute'); at.attribute_name='lock'; at.attribute_type='GEOMETRY'; mu=nt.nodes.new('ShaderNodeMath'); mu.operation='MULTIPLY_ADD'; nt.links.new(at.outputs['Fac'],mu.inputs[0]); mu.inputs[1].default_value=k; mu.inputs[2].default_value=1.
    for h in [q for q in nt.nodes if q.type=='BSDF_HAIR_PRINCIPLED']:
        if rough: h.inputs['Roughness'].default_value=rough
        i=h.inputs.get('Melanin')
        if h.parametrization!='MELANIN' or i is None or not i.links: continue
        x=nt.nodes.new('ShaderNodeMath'); x.operation='MULTIPLY'; nt.links.new(i.links[0].from_socket,x.inputs[0]); nt.links.new(mu.outputs[0],x.inputs[1]); nt.links.new(x.outputs[0],i)
if __name__=='__main__':
    for name in [q for q in args() if '=' not in q]:
        reset(); g=np.random.default_rng(int(kv.get('seed',5)))
        with bpy.data.libraries.load(ROOT+src+f'/{name}.blend',link=False) as (s,d): d.collections=[c for c in(name,name+'f') if c in s.collections]
        C=d.collections[0]; CF=d.collections[1] if len(d.collections)>1 else None; H=next(q for q in C.objects if q.type=='CURVES' and q.name.startswith('strands_')); P,f,r=poly(H); X,e,lock=comb(P,f,g); mat=H.data.materials[0]; r0,r1=float(r[f[:-1]].max()),float(r[f[1:]-1].min()); nm=H.name; M4=H.matrix_world.copy(); bpy.data.objects.remove(H,do_unlink=True); H=curves(nm,X,e,mat,r0,r1,C); H.matrix_world=M4; a=H.data.attributes.new('lock','FLOAT','CURVE'); a.data.foreach_set('value',lock); shade(mat,F('shade',.34),F('rough',.25))
        for o_ in {o_ for c_ in d.collections for o_ in c_.objects if o_.type=='MESH'}:                    # between the hairs it is dark, not golden
            for m_ in o_.data.materials:
                if m_ and m_.name.startswith('cap_') and not m_.get('dark'):
                    i=next(q for q in m_.node_tree.nodes if q.type=='BSDF_PRINCIPLED').inputs['Base Color']; c=np.array(i.default_value[:3]); l=float(c@[.2126,.7152,.0722]); c=(l+(c-l)*F('tint',.42))*F('deep',.42); i.default_value=(*c,1); m_['dark']=1; print('under the hair',c.round(4),flush=True)
        if CF:
            o=[q for q in CF.objects if q.name.startswith('far_')]; pk=np.arange(len(e))%max(6,round(len(e)/3333))==0
            for q in o: _,ff,fr=poly(q); a0,a1=float(fr[ff[:-1]].max()),float(fr[ff[1:]-1].min()); nm=q.name; bpy.data.objects.remove(q,do_unlink=True); z=curves(nm,X[pk][:,::2],np.maximum((e[pk]+1)//2,2),mat,a0,a1,CF); a=z.data.attributes.new('lock','FLOAT','CURVE'); a.data.foreach_set('value',lock[pk])
        body=next(q for q in C.objects if q.name.startswith(name+'_skin_f')); mi=np.empty(len(body.data.polygons),np.int32); body.data.polygons.foreach_get('material_index',mi); assert (mi==1).sum()>1500 and body.data.materials[1].name.startswith('underlayer'),'underlayer missing on '+name
        os.makedirs(ROOT+out,exist_ok=True); t=ROOT+out+f'/{name}.blend'; bpy.data.libraries.write(t+'.new',set(d.collections),fake_user=True); os.replace(t+'.new',t); print('SAVED',name,t,os.path.getsize(t),flush=True)
    sys.stdout.flush(); os._exit(0)
