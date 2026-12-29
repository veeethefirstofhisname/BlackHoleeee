"""cloth can lie in long folds, but it can not form a round hill or a round hollow: for that it would have to stretch. The sewing simulation (gp_tailor.py) pushes the cloth of the shoulders into a nest of just such small hills, and low sun shows each of them.
Here they go: where the surface is bent in BOTH directions at once within one to three centimetres, everything of that size is taken out of the shape; long folds (bent in one direction only), the shape of the body and the fine relief of the seams stay.
    h = calm(v, f, at, say)      v points of one side of a garment (n x 3, metres), f its triangles, at: how much of the effect is wanted at each point (0..1); gives metres along the normal
    g = slope(v, f, h)           slope of a height on the surface, for the picture of the normals"""
import sys; sys.dont_write_bytecode=True
import numpy as np
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import splu
unit=lambda x:x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-12)
def ease(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def pieces(v,f):
    e=[v[f[:,(i+2)%3]]-v[f[:,(i+1)%3]] for i in range(3)]; c=np.cross(e[0],e[1]); A2=np.maximum(np.linalg.norm(c,axis=1),1e-12); return e,c,A2
class Net:
    """the piece of cloth as a net on which something can spread evenly, however uneven its triangles are"""
    def __init__(s,v,f):
        n=len(v); e,c,A2=pieces(v,f); w=[np.clip(-(e[(i+1)%3]*e[(i+2)%3]).sum(1)/A2,.02,20.)/2 for i in range(3)]; I=np.concatenate([f[:,(i+1)%3] for i in range(3)]); J=np.concatenate([f[:,(i+2)%3] for i in range(3)]); W=np.concatenate(w)
        M=coo_matrix((np.r_[W,W],(np.r_[I,J],np.r_[J,I])),shape=(n,n)).tocsc(); s.L=diags(np.asarray(M.sum(1)).ravel()).tocsc()-M; s.A=np.maximum(np.bincount(f.ravel(),np.repeat(A2/6,3),n),1e-10); s.v,s.f,s.n=v,f,n; s.lu={}
        k=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1); u,m=np.unique(k,axis=0,return_counts=True); s.rim=np.zeros(n,bool); s.rim[u[m==1].ravel()]=True
    def soft(s,x,size,times=1):
        """x spread over a circle of this size (standard deviation, metres)"""
        if size not in s.lu: s.lu[size]=splu((diags(s.A)+(size*size/6)*s.L).tocsc(),permc_spec='MMD_AT_PLUS_A',options=dict(SymmetricMode=True))
        for _ in range(3*times): x=s.lu[size].solve(s.A*x if x.ndim==1 else s.A[:,None]*x)
        return x
    def shape(s,x,size):
        """the same, but round things keep their size (a shoulder does not shrink)"""
        a=s.soft(x,size); b=s.soft(a,size); c=s.soft(b,size); return 3*a-3*b+c
def bent(v,f,A,rim):
    """how much each point is bent in both directions at once (1/m2; + hill or hollow, - saddle)"""
    e,_,_=pieces(v,f); l=[np.maximum(np.linalg.norm(x,axis=1),1e-12) for x in e]; k=np.full(len(v),2*np.pi)
    for i in range(3): c=-(e[(i+1)%3]*e[(i+2)%3]).sum(1)/(l[(i+1)%3]*l[(i+2)%3]); k-=np.bincount(f[:,i],np.arccos(np.clip(c,-1,1)),len(v))
    k[rim]=0; return k/A
def normals(v,f): _,c,_=pieces(v,f); return unit(np.stack([np.bincount(f.ravel(),np.repeat(c[:,i],3),len(v)) for i in range(3)],1))
def calm(v,f,at,say=print,name='',small=.0045,large=.045,lo=35.,hi=130.,most=.016):
    us=np.unique(f); rm=np.full(len(v),-1); rm[us]=np.arange(len(us)); F=rm[f]; X=v[us]; N=Net(X,F); a=N.shape(X,small); b=N.shape(X,large); K=N.soft(bent(a,F,N.A,N.rim)-bent(b,F,N.A,N.rim),.006)          # what the body gives (a shoulder is round too) does not count
    k=N.soft(np.abs(K),.013); no=normals(b,F)
    edge=N.soft(N.rim.astype(float),.010); w=ease(lo,hi,k)*at[us]; w=N.soft(w,.009)*at[us]*(1-ease(.10,.45,edge))*ease(.45,.75,N.soft((normals(X,F)*no).sum(1),.006))          # in the depth of an armpit the cloth lies on itself: it stays as it is
    d=((a-b)*no).sum(1); h=-np.clip(w*d,-most,most); out=np.zeros(len(v)); out[us]=h
    say('   calm',name,'%d points, %.0f %% of the cloth, height mm'%(len(us),100*(N.A*(w>.5)).sum()/N.A.sum()),(np.quantile(h,[.01,.05,.95,.99])*1000).round(1).tolist(),'roundness 50/90/99 %%: %s'%np.quantile(k,[.5,.9,.99]).round().tolist()); return out,dict(K=K,k=k,w=w,us=us)
def slope(v,f,h):
    e,c,A2=pieces(v,f); q=unit(c); g=sum(h[f[:,i]][:,None]*np.cross(q,e[i]) for i in range(3))/A2[:,None]; n=len(v); W=np.maximum(np.bincount(f.ravel(),np.repeat(A2,3),n),1e-12); return np.stack([np.bincount(f.ravel(),np.repeat(g[:,i]*A2,3),n)/W for i in range(3)],1)
