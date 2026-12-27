import sys; sys.path.insert(0,'/home/user/BlackHoleeee/glacier-line/game/tool')
import numpy as np, cv2
from ground import *
import ground
G=Ground(); x0,y0,w,h=-262,2700,320,190; st=.5; X,Y,H,M,O=G.patch(x0,y0,int(w/st),int(h/st),st); im=ground.picture(H,M,st); cv2.imwrite('/tmp/claude-0/s/952884577171/scratchpad/dem/lanepaint.jpg',cv2.resize(im[...,::-1],None,fx=2,fy=2,interpolation=cv2.INTER_AREA),[1,88])
print(NAMES); Q=np.array(VI.LANES['water'][1],float)+[DX,DY]; print('lane water points',np.round(Q[-4:],1).tolist()); 
from village import *
