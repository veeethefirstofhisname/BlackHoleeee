import sys; sys.path.insert(0,'/home/user/BlackHoleeee/glacier-line/game/tool')
import numpy as np
from ground import *
N=Net(base2())
for nm,end in (('hill',1),('station',0),('ridge',1),('forest',0)):
    l=N.ways[nm]; m=l.into; e=(l.s[-1]-l.s) if end else l.s; o=np.argsort(e); r=m.rim(l.P[:,0],l.P[:,1]); R=l.right(); print(nm,'into',[k for k,v in N.ways.items() if v is m])
    for k in o[:80:4]:
        a=[float(m.rim(*(l.P[k,:2]+R[k]*u*(l.hw[k]))[:,None])[0]) for u in(-1,0,1)]; ok,uu,rr,zm=m.near(l.P[k:k+1,0],l.P[k:k+1,1],40.); print('  e %.1f z %.2f main %.2f | rim left %.1f middle %.1f right %.1f | hw %.2f ext %.1f %.1f cs %.3f mouth %.2f dip %.2f'%(e[k],l.P[k,2],zm[0],*a,l.hw[k],l.ext[0,k],l.ext[1,k],l.cs[k],l.mouth[k],l.dip[k]))
