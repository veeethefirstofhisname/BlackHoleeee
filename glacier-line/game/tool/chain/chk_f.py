import sys; sys.path.insert(0,'/home/user/BlackHoleeee/glacier-line/game/tool')
import numpy as np, ground
from ground import *
G=ground.Ground(); N=G.net; l=N.ways['forest']; print('line',l.s[-1],len(l.s))
for s in (400,718,722,1301,1307,1700,2000,2174,2300,2308,2316,2324,2400,2524):
    i=int(np.argmin(np.abs(l.s-s))); x,y,z=l.P[i]; X,Y,H,M,h=G.patch(x-4,y-4,17,17,.5); print(s,'line %.1f %.1f %.2f'%(x,y,z),'ground in the middle %.2f'%H[8,8],'bridge',bool(l.bridge[i]),'on',bool(l.on[i]),'cs %.3f hw %.2f'%(l.cs[i],l.hw[i]), 'crag %.2f'%G.parts['crag'][8,8],'pull',np.round(G.parts['pull'][8,8],2))
