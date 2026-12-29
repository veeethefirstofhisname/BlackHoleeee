"""jumps.py WHO …: neighbouring points of a finished figure (fbx) that hang on quite different bones: there the cloth or skin tears in motion"""
import sys,numpy as np,collections
sys.path.insert(0,'/home/user/BlackHoleeee/glacier-line/game/tool'); import fg_fbx
P='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/people/'
def find(x,name): return [k for k in x.kids if k.name==name]
def read(w):
    r=fg_fbx.load(P+w+'.fbx'); o=find(r,'Objects')[0]; g=[k for k in o.kids if k.name=='Geometry'][0]; V=find(g,'Vertices')[0].p[0].reshape(-1,3)/100.; T=find(g,'PolygonVertexIndex')[0].p[0].copy(); T=np.where(T<0,-T-1,T).reshape(-1,3); m=find(find(g,'LayerElementMaterial')[0],'Materials')[0].p[0]
    cl=[k for k in o.kids if k.name=='Deformer' and k.p[-1]=='Cluster']; W=np.zeros((len(V),len(cl)),np.float32); names=[]
    for j,k in enumerate(cl):
        names.append(str(k.p[1]).split('\x00')[0]); i=find(k,'Indexes'); q=find(k,'Weights')
        if i: W[i[0].p[0],j]=q[0].p[0]
    mats=[str(k.p[1]).split('\x00')[0] for k in o.kids if k.name=='Material']; return V,T,m,W,names,mats
if __name__=='__main__':
    for w in sys.argv[1:]:
        V,T,m,W,names,mats=read(w); E=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); M=np.tile(m,3); d=np.abs(W[E[:,0]]-W[E[:,1]]).sum(1); l=np.linalg.norm(V[E[:,0]]-V[E[:,1]],axis=1); k=(d>1.5)&(l<.04)
        far=k&~np.array([False]*len(E)); print(w,'jumps',int(k.sum()),collections.Counter((mats[M[i]] if M[i]<len(mats) else M[i],names[W[E[i,0]].argmax()],names[W[E[i,1]].argmax()]) for i in np.where(far)[0]).most_common(5),np.round(V[E[k,0]].min(0),2).tolist() if k.any() else '',np.round(V[E[k,0]].max(0),2).tolist() if k.any() else '')
