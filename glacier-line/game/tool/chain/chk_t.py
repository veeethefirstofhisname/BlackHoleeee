import sys; sys.path.insert(0,'/home/user/BlackHoleeee/glacier-line/game/tool')
import numpy as np, json, os
from roads import height, PK
import hull
V='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/valley/'
I=json.load(open(PK+'land/index.json')); Hh=height()
for nm in ('forest','ridge','gorge','east','west','hill','station'):
    q=np.load(V+'way_%s.npz'%nm); P=q['P']; s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P[:,:2],axis=0),axis=1))]; z=Hh(P[:,0],P[:,1]); d=z-P[:,2]; b=np.abs(d)>.25; print(nm,len(P),'tile against way: middle %.3f, over 25 cm on %d of %d points, largest %.2f'%(np.nanmedian(np.abs(d)),b.sum(),len(P),np.nanmax(np.abs(d))))
    if nm=='forest':
        for k in np.flatnonzero(b)[::12][:14]: 
            t=[(n,r[2]) for n,r in I.items() if r[0]<=P[k,0]<=r[0]+r[2] and r[1]<=P[k,1]<=r[1]+r[2]]; print('   %.0f'%s[k],np.round(P[k],1),'%.2f'%d[k],t,'nearest way %.1f'%hull.near(P[k,0]-2,P[k,1]-2,P[k,0]+2,P[k,1]+2))
os.system('ls -la --time-style=full-iso '+V+'crags.npz '+PK+'land/index.json | cut -c20-')
