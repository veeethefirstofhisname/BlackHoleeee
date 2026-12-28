"""a piece of the finished ground as a model for the viewer: model.py x0 y0 x1 y1 step name [error]"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); from ground import *; import glm,json,meshoptimizer as mo
import ctypes as ct; _f=mo.simplifier.lib.meshopt_simplifyWithAttributes; _u,_p=ct.c_size_t,ct.POINTER; _f.argtypes=[_p(ct.c_uint),_p(ct.c_uint),_u,_p(ct.c_float),_u,_u,_p(ct.c_float),_u,_p(ct.c_float),_u,_p(ct.c_ubyte),_u,ct.c_float,ct.c_uint,_p(ct.c_float)]; _f.restype=_u      # the wrapper forgets the types
PKG=W0+'b3d/game/pkg/'; GMAT='ground_game'
def mesh(X,Y,H,M,O,err=.03,w=.12,lock=True,keep=None,nrm=None,pull=None):
    """triangles of a grid, simplified: error in metres, a change of a layer by 1 counts like w metres, a change of the direction by 1 (60 degrees) half of that; the points in keep all stay"""
    ny,nx=H.shape; at=np.array([X[0,0],Y[0,0],0.]); v=np.stack([X-at[0],Y-at[1],H],-1); v=(v if pull is None else v+pull).reshape(-1,3).astype(np.float32); st=X[0,1]-X[0,0]; n=np.stack([-np.gradient(H,axis=1)/st,-np.gradient(H,axis=0)/st,np.ones_like(H)],-1) if nrm is None else nrm; n=n/np.linalg.norm(n,axis=-1,keepdims=True); i=np.arange(nx*ny).reshape(ny,nx); a,b,c,d=i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]; e=np.abs(H[:-1,:-1]-H[1:,1:])<=np.abs(H[:-1,1:]-H[1:,:-1]); q=~(O[:-1,:-1]&O[:-1,1:]&O[1:,1:]&O[1:,:-1])
    f=np.concatenate([np.stack([a,b,c],-1)[e&q],np.stack([a,c,d],-1)[e&q],np.stack([a,b,d],-1)[~e&q],np.stack([b,c,d],-1)[~e&q]]).astype(np.uint32); L=M.reshape(-1,M.shape[-1]).astype(np.float32)
    # triangles in small blocks: the simplifier likes neighbours together
    if err>0:
        out=np.empty(f.size,np.uint32); r=np.zeros(1,np.float32); lk=None if keep is None else keep.reshape(-1).astype(np.uint8); k=mo.simplify_with_attributes(out,f.reshape(-1).copy(),v,np.c_[L,n.reshape(-1,3)].astype(np.float32),np.r_[np.full(L.shape[1],w),np.full(3,w*.5)].astype(np.float32),vertex_lock=lk,target_index_count=0,target_error=err,options=(mo.SIMPLIFY_LOCK_BORDER if lock else 0)|mo.SIMPLIFY_ERROR_ABSOLUTE,result_error=r); f=out[:k].reshape(-1,3)
    return at,v,n.reshape(-1,3).astype(np.float32),L,f
def save(name,at,v,n,L,f,mat=GMAT,lib='game',folder=PKG,step=.002):
    k=glm.write(folder+name+'.glm',v,n,L,f,[[mat,0,len(f)]],step=step,nbit=11,cstep=[1/64.]*L.shape[1],name=name,lib=lib,kind='solid',at=at.tolist()); return k
if __name__=='__main__':
    x0,y0,x1,y1,st=(float(a) for a in sys.argv[1:6]); err=float(sys.argv[7]) if len(sys.argv)>7 else .03; t=time.time(); G=Ground(); X,Y,H,M,O=G.patch(x0,y0,int(round((x1-x0)/st))+1,int(round((y1-y0)/st))+1,st); t1=time.time(); m=mesh(X,Y,H,M,O,err); k=save(sys.argv[6],*m); print(sys.argv[6],'grid',H.shape,'triangles',2*H.size,'->',len(m[4]),'%.2f MB'%(k/1e6),'%.1f bytes a triangle'%(k/len(m[4])),'patch',round(t1-t,1),'mesh',round(time.time()-t1,1),'s')
