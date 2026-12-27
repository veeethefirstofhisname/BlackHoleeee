import sys; sys.path.insert(0,'/home/user/BlackHoleeee/glacier-line/game/tool'); import numpy as np; from scipy.spatial import cKDTree
V='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/valley/'; P=np.load(V+'stream.npy'); s=np.r_[0,np.cumsum(np.hypot(*np.diff(P[:,:2],axis=0).T))]
A={n:np.load(V+'way_%s.npz'%n)['P'][:,:2] for n in('gorge','east','west','forest','ridge','trail','view')}; A['rail']=np.load(V+'rail.npz')['P'][:,:2]
for n,p in A.items():
    d,i=cKDTree(p).query(P[:,:2]); print(n,[(int(a),int(d[(s>=a)&(s<a+300)].min())) for a in range(0,6300,300)])
