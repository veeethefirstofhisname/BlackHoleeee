"""measures the ground of the valley around the houses: venv/bin/python st_houses_ground.py -> geo/st_houses_ground.npz (needed when the ground changes; st_houses.py calls it when the file is missing)"""
import sys,os; sys.dont_write_bytecode=True; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from cover import Tiles
T=Tiles()
def grid(x0,y0,a,xs,ys):
    c,s=np.cos(np.radians(a)),np.sin(np.radians(a)); X,Y=np.meshgrid(xs,ys); return T((x0+X*c-Y*s).ravel(),(y0+X*s+Y*c).ravel())[0].reshape(X.shape)
S=dict(ruedi=(1561.1,1863.1,170.1,-20,20,-20,16),demir=(569.7,2010.1,140.8,-20,20,-26,16),hotel=(-295,2791.3,-17,-46,46,-34,46),grave=(-121,2712,14,-9,9,-10,10),bakery=(-174,2681,4,-10,10,-14,-2))
o={}
for n,(x,y,a,x0,x1,y0,y1) in S.items(): xs=np.arange(x0,x1+.01,.25); ys=np.arange(y0,y1+.01,.25); o[n]=grid(x,y,a,xs,ys).astype(np.float32); o[n+'_f']=np.array([x,y,a,x0,y0,.25])
np.savez('/tmp/claude-0/s/952884577171/scratchpad/b3d/geo/st_houses_ground.npz',**o)
