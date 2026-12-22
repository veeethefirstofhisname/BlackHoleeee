"""the strip with the buttons that closes a shirt in front"""
from mats import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def button_mat(col): return plain('button_%02x%02x%02x'%tuple(int(c*255) for c in col),col,.28,coat=.5,var=.10,scale=300.)
def disc(c,n,up,r,seed):
    """a shirt button with a raised rim and four holes; returns points, faces, faces of the holes"""
    n=n/np.linalg.norm(n); a=up-n*(up@n); a/=np.linalg.norm(a); b=np.cross(n,a); q=.4*np.sin(seed*2.3); a,b=a*np.cos(q)+b*np.sin(q),b*np.cos(q)-a*np.sin(q); prof=[(1.,0.),(1.,.0011),(.93,.0016),(.80,.0016),(.68,.0011),(.0,.0010)]; m=24; V=[];F=[]; t=np.linspace(0,2*np.pi,m,endpoint=False)
    for k,(s,h) in enumerate(prof):
        V.append(c+n*h+(a[None]*np.cos(t)[:,None]+b[None]*np.sin(t)[:,None])*r*max(s,1e-4))
        if k: i=np.arange(m); F.append(np.stack([(k-1)*m+i,(k-1)*m+(i+1)%m,k*m+(i+1)%m,k*m+i],1))
    V=np.concatenate(V); F=np.concatenate(F); H=[];G=[]; w=np.linspace(0,2*np.pi,8,endpoint=False)
    for j in range(4): o=c+n*.00125+(a*np.cos(np.pi/4+j*np.pi/2)+b*np.sin(np.pi/4+j*np.pi/2))*r*.27; H.append(o+(a[None]*np.cos(w)[:,None]+b[None]*np.sin(w)[:,None])*r*.115); G+=[[j*8,j*8+1,j*8+2,j*8+3],[j*8,j*8+3,j*8+4,j*8+7],[j*8+4,j*8+5,j*8+6,j*8+7]]
    return V,F,np.concatenate(H),np.array(G)
def close_front(f,pairs,R,below,reach=.075):
    """draws the two front edges of a shirt together until they meet, and the cloth beside them follows; the strip then lies flat on it.
    f: the finished shirt, pairs: points of its two edges, R: the standing figure, below: what lies underneath"""
    from scipy.spatial import cKDTree
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    me=f.data; n=len(me.vertices); V=np.empty(n*3); me.vertices.foreach_get('co',V); V=V.reshape(-1,3); e=np.empty(len(me.edges)*2,np.int64); me.edges.foreach_get('vertices',e); e=e.reshape(-1,2); L=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(n,n)),directed=False)[1]
    T=np.array(pairs); T=T[np.argsort(-R[T[:,0],2])]; A,B=T[:,0],T[:,1]; sm=lambda X,k: X if k==0 else sm(np.concatenate([X[:1],(X[:-2]+2*X[1:-1]+X[2:])/4,X[-1:]]),k-1); m=sm((V[A]+V[B])/2,6); up=np.interp(np.arange(len(A)),[0,1,2,3],[.80,.95,1.,1.])[:,None]; g0=np.linalg.norm(V[A]-V[B],axis=1).max(); T0=V[B]-V[A]
    k=np.nonzero(np.isin(L,np.unique(L[T.ravel()])))[0]; dA,iA=cKDTree(R[A]).query(R[k],k=4); dB,iB=cKDTree(R[B]).query(R[k],k=4); own=dA[:,0]<=dB[:,0]; d=np.where(own[:,None],dA,dB); w=1/(d+1e-4)**2; w/=w.sum(1,keepdims=True); mv=np.where(own[:,None,None],((m-V[A])*up)[iA],((m-V[B])*up)[iB]); s=np.clip(1-d[:,0]/reach,0,1); s=s*s*(3-2*s); V[k]+=(mv*w[...,None]).sum(1)*s[:,None]
    tt=sm(V[B]-V[A]+(sm(V[B],3)-sm(V[A],3)),2) if g0<.004 else sm(np.array(T0),4); tt/=np.linalg.norm(tt,axis=1,keepdims=True); r_=np.where(own,iA[:,0],iB[:,0]); h=((V[k]-m[r_])*tt[r_]).sum(1); c_=(s>0)&(np.abs(R[k,0])<.045); over=np.where(own,np.maximum(h+.0004,0),np.minimum(h-.0004,0))*c_*np.clip(s*3,0,1); V[k]-=tt[r_]*over[:,None]          # above the top button neither side crosses the middle
    # doubled cloth beside the buttons does not take sharp folds
    E=np.concatenate([e,T,T,T]); dg=np.maximum(np.bincount(E.ravel(),minlength=n),1)[:,None]; q=np.zeros(n); q[k]=np.clip((.045-d[:,0])/.025,0,1)*.6; low=R[k,2].min()+.012; q[(R[:,2]<low)]=0
    for _ in range(24): a=np.zeros((n,3)); np.add.at(a,E[:,0],V[E[:,1]]); np.add.at(a,E[:,1],V[E[:,0]]); V+=(a/dg-V)*q[:,None]
    for i in k[s>0]:
        l,no,_,_=below.find_nearest(Vector(V[i]),.10)
        if l is None: continue
        h=(Vector(V[i])-l).dot(no)
        if h<.0035: V[i]+=np.array(no)*(.0035-h)
    me.vertices.foreach_set('co',V.ravel()); me.update(); print('   front closed',f.name,'from',round(g0*1000),'to',round(np.linalg.norm(V[A]-V[B],axis=1)[3:].max()*1000),'mm')
def placket(f,pairs,R,coll,width=.026,every=.082,col=(.80,.79,.75)):
    """f: the finished shirt, pairs: points of its two front edges, R: the standing figure"""
    me=f.data; me.update(); n=len(me.vertices); V=np.empty(n*3); me.vertices.foreach_get('co',V); V=V.reshape(-1,3); N=np.empty(n*3); me.vertices.foreach_get('normal',N); N=N.reshape(-1,3); T=np.array(pairs); T=T[np.argsort(-R[T[:,0],2])]; A,B=T[:,0],T[:,1]; tree=BVHTree.FromPolygons(V.tolist(),[tuple(p.vertices) for p in me.polygons]); mid=V.mean(0)
    sm=lambda X,k=2: X if k==0 else sm(np.concatenate([X[:1],(X[:-2]+2*X[1:-1]+X[2:])/4,X[-1:]]),k-1); a,b=sm(V[A],3),sm(V[B],3); na=N[A]+N[B]; na*=np.sign(((a-mid)*na).sum(1))[:,None]; na=sm(na,4); na/=np.linalg.norm(na,axis=1,keepdims=True); t=b-a; t-=na*(t*na).sum(1,keepdims=True); g=np.linalg.norm(t,axis=1); t=sm(t/np.maximum(g,1e-6)[:,None],4); t/=np.linalg.norm(t,axis=1,keepdims=True); g=np.linalg.norm(b-a,axis=1)
    back=.007; W_=np.maximum(np.convolve(np.r_[g[0],g[0],g,g[-1],g[-1]],np.ones(5)/5,'valid')+.015,width-back); z_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))]; tp=np.clip(z_/.035,0,1); tp=.12+.88*tp*tp*(3-2*tp); W_=W_*tp; S=np.array([-1.,0.,.18,.40,.60,.80,.94,1.]); up=np.array([.0012,.0024,.0031,.0034,.0036,.0036,.0033,.0012]); X=np.empty((len(A),len(S),3))
    for i in range(len(A)):
        for j,s in enumerate(S):
            d=s*back*tp[i] if s<0 else s*W_[i]; p=a[i]+t[i]*d; l,m_,_,q=tree.find_nearest(Vector(p),.02); gap=0<d<g[i]
            if l is not None and not gap: m_=np.array(m_); m_*=np.sign(m_@na[i]) or 1; h=(p-np.array(l))@m_; p=p+m_*max(0,-h)+na[i]*0
            X[i,j]=p+na[i]*up[j]
    for _ in range(3): X[1:-1]=(X[:-2]+2*X[1:-1]+X[2:])/4; X[:,1:-1]=(X[:,:-2]+4*X[:,1:-1]+X[:,2:])/6
    r,c=X.shape[:2]; i,j=np.meshgrid(np.arange(r-1),np.arange(c-1),indexing='ij'); i,j=i.ravel(),j.ravel(); F=np.stack([i*c+j,i*c+j+1,(i+1)*c+j+1,(i+1)*c+j],1); P=X.reshape(-1,3); fn=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,3]]-P[F[:,0]]).sum(0)
    if fn@na.mean(0)<0: F=F[:,::-1]
    q=bpy.data.meshes.new('placket'); q.from_pydata(P.tolist(),[],F.tolist()); q.materials.append(me.materials[0]); q.polygons.foreach_set('use_smooth',np.ones(len(F),bool)); lv=np.empty(len(me.loops),np.int64); me.loops.foreach_get('vertex_index',lv); L=np.zeros(n,np.int64); L[lv]=np.arange(len(lv)); ql=F.ravel(); row,cl=ql//c,ql%c
    for uv in me.uv_layers: k=np.empty(len(lv)*2,np.float32); uv.data.foreach_get('uv',k); k=k.reshape(-1,2); w=q.uv_layers.new(name=uv.name); w.data.foreach_set('uv',k[L[A[row]]].ravel())
    if 'cloth' in me.attributes: k=np.empty(len(lv)*3,np.float32); me.attributes['cloth'].data.foreach_get('vector',k); k=k.reshape(-1,3)[L[A]]; k[:,0]=np.median(k[:,0]); k=k[row]; sg=np.sign(np.median(R[B,0]-R[A,0])) or 1.; dd=np.where(S[cl]<0,S[cl]*back,S[cl]*np.median(W_)); k[:,0]+=sg*dd; k[:,2]=1; q.attributes.new('cloth','FLOAT_VECTOR','CORNER').data.foreach_set('vector',k.astype(np.float32).ravel())
    q.update(); o=bpy.data.objects.new(f.name+'_placket',q); coll.objects.link(o); z=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X[:,3],axis=0),axis=1))]; BV=[];BF=[];HV=[];HF=[];kb=kh=0
    for m,d in enumerate(np.arange(.034,z[-1]-.03,every)):
        k=min(int(np.searchsorted(z,d)),r-2); w=(d-z[max(k-1,0)])/max(z[k]-z[max(k-1,0)],1e-6); c0=X[max(k-1,0),3]*(1-w)+X[k,3]*w; v,ff,hv,hf=disc(c0+na[k]*.0002,na[k],X[max(k-1,0),3]-X[k+1,3],.0054,m+len(A)); BV.append(v); BF.append(ff+kb); HV.append(hv); HF.append(hf+kh); kb+=len(v); kh+=len(hv)
    r=[o]
    if BV: r+=[mesh(f.name+'_buttons',np.concatenate(BV),np.concatenate(BF),mat=button_mat(col),coll=coll),mesh(f.name+'_holes',np.concatenate(HV),np.concatenate(HF),mat=plain('button_hole',(.02,.018,.016),.9),coll=coll)]
    print('   button strip',f.name,'gap was up to',round(g.max()*1000),'mm,',len(BV),'buttons'); return r
