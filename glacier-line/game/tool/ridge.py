"""ridge.py: the ridge caps of the church hovered 8 to 10 cm above the top row of its tiles: they come down onto it. To run after every pack.py village; can be run again at any time"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import glm,numpy as np,os
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
P='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/pkg/church.glm'; DOWN=.078
H,v,n,c,f=glm.read(P); v=np.asarray(v,np.float64).copy(); f=np.asarray(f).reshape(-1,3).astype(np.int64)
_,w=np.unique(np.round(v*500).astype(np.int64),axis=0,return_inverse=True); w=w.ravel(); g=w[f]; lab=connected_components(coo_matrix((np.ones(2*len(g)),(np.r_[g[:,0],g[:,1]],np.r_[g[:,1],g[:,2]])),(w.max()+1,)*2),directed=False)[1][w]; N=lab.max()+1
lo=np.full((N,3),1e9); hi=-lo; [np.minimum.at(lo[:,k],lab,v[:,k]) or np.maximum.at(hi[:,k],lab,v[:,k]) for k in range(3)]
caps=(np.abs(lo[:,0])<.2)&(np.abs(hi[:,0])<.2)&(hi[:,0]-lo[:,0]>.1)&(lo[:,2]>12.8)&(hi[:,2]<13.35)&(hi[:,1]-lo[:,1]>.2)&(hi[:,1]-lo[:,1]<.7); top=np.median(hi[caps,2]) if caps.any() else 0; print('ridge caps',int(caps.sum()),'top %.3f, foot %.3f'%(top,np.median(lo[caps,2])))
if top>13.13:
    v[caps[lab],2]-=DOWN; info={a:b for a,b in H.items() if a not in('nv','nt','lo','step','m','cl','cs','parts','size','bytes')}; glm.write(P+'.new',v,np.asarray(n,np.float64),np.asarray(c),f.astype(np.uint32),H['parts'],H['step'],int(H['m']+1).bit_length(),H['cs'],**info); os.replace(P+'.new',P); print('lowered by',DOWN)
else: print('nothing to do')
