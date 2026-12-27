import sys; sys.path.insert(0,'/home/user/BlackHoleeee/glacier-line/game/tool')
import numpy as np, glm, os
PL='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/place/'; PK='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/pkg/'
spots=[(-202.6,2734.8,3.),(-177.8,2733,3.2),(-150.1,2735.1,2.6),(-143.6,2669.6,8.8),(-107.6,2547,34.4)]
box={}
for f in ('town','walls','bridges'):
    q=np.load(PL+f+'.npz')
    for n in q.files:
        M=q[n].reshape(-1,3,4); near=[(i,s) for s in spots for i in np.flatnonzero(np.hypot(M[:,0,3]-s[0],M[:,1,3]-s[1])<25)]
        if not near: continue
        p=n.replace('__','/')
        if p not in box:
            H,v,_,_,fc=glm.read(PK+p+'.glm'); a=np.array(H.get('at',[0,0,0]),float); box[p]=v+a
        v=box[p]
        for i,s in near:
            w=v@M[i,:,:3].T+M[i,:,3]; d=np.linalg.norm(w-np.array(s),axis=1); k=int(np.argmin(d))
            if d[k]<1.0: print('%-40s %d nearest point %.2f m from (%.1f %.1f %.1f): at (%.2f %.2f %.2f), stands at (%.1f %.1f %.2f), box %s..%s'%(p,i,d[k],*s,*w[k],*M[i,:,3],np.round(w.min(0),1),np.round(w.max(0),1)))
