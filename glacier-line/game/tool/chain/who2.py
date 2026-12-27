import sys; sys.path.insert(0,'/home/user/BlackHoleeee/glacier-line/game/tool')
import numpy as np, glm
PL='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/place/'; PK='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/pkg/'
x,y,r=[float(a) for a in sys.argv[1:4]]
for f in ('town','walls','bridges'):
    q=np.load(PL+f+'.npz')
    for n in q.files:
        M=q[n].reshape(-1,3,4); d=np.hypot(M[:,0,3]-x,M[:,1,3]-y)
        for i in np.flatnonzero(d<r): print('%-36s %5.1f m (%.1f %.1f %.2f)'%(n,d[i],*M[i,:,3]))
q=np.load(PL+'forest.npz'); nm=[str(a) for a in q['names']]; d=np.hypot(q['x']-x,q['y']-y); c=(d<r); import collections; print('forest things',c.sum(),collections.Counter(nm[k] for k in q['kind'][c]).most_common(8))
