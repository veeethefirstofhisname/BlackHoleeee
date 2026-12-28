"""closed bodies that stand inside out are turned round (the same rule as in st_coach_kit.py, but usable without Blender)"""
import numpy as np
def rightway(K):
    """boxes set with axes of the wrong hand stand inside out, and Unreal draws no back sides: turns every closed body of the kit whose volume is negative. Open skins stay as they are. Returns how many it turned"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; off=0; turned=0
    for i,(v,q) in enumerate(zip(K.V,K.Q)):
        g=np.unique(np.round(v,6),axis=0,return_inverse=True)[1].ravel()[q-off]; N=int(g.max())+1; e0,e1=g.ravel(),np.roll(g,-1,1).ravel(); l=connected_components(coo_matrix((np.ones(len(e0)),(e0,e1)),shape=(N,N)),directed=False)[1]; body=l[g[:,0]]; k=e0!=e1; a=e0[k].astype(np.int64)*N+e1[k]; b=e1[k].astype(np.int64)*N+e0[k]; u,c=np.unique(a,return_counts=True); p=np.minimum(np.searchsorted(u,a),len(u)-1); r=np.minimum(np.searchsorted(u,b),len(u)-1); odd=(u[r]!=b)|(c[r]!=c[p])
        open_=np.bincount(l[e0[k]],odd,l.max()+1)>0; n_=np.bincount(l,minlength=l.max()+1); P=np.zeros((N,3)); P[np.unique(np.round(v,6),axis=0,return_inverse=True)[1].ravel()]=v; o=np.stack([np.bincount(l,P[:,j],l.max()+1) for j in range(3)],1)/n_[:,None]; w=P[g]-o[body][:,None]; vol=np.bincount(body,(w[:,0]*(np.cross(w[:,1],w[:,2])+np.cross(w[:,2],w[:,3]))).sum(1)/6,l.max()+1); bad=~open_&(vol<-1e-12); f=bad[body]
        if f.any(): K.Q[i]=q.copy(); K.Q[i][f]=q[f][:,[1,0,3,2]]; turned+=int(bad.sum())
        off+=len(v)
    return turned
