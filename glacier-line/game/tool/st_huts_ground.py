"""measures the ground of the valley around the lonely houses: venv/bin/python st_huts_ground.py -> geo/st_huts_ground.npz (needed when the ground changes; st_huts.py calls it when the file is missing)"""
import sys,os; sys.dont_write_bytecode=True; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from cover import Tiles
from st_huts_base import PLOT,AREA,B_
if __name__=='__main__':
    T=Tiles(); o={}
    for n,(x,y,z,a) in PLOT.items():
        x0,x1,y0,y1=AREA[n]; s=.125 if n=='look' else .25; xs=np.arange(x0,x1+.01,s); ys=np.arange(y0,y1+.01,s); c,q=np.cos(np.radians(a)),np.sin(np.radians(a)); X,Y=np.meshgrid(xs,ys); h=T((x+X*c-Y*q).ravel(),(y+X*q+Y*c).ravel())[0].reshape(X.shape)-z
        o['hut_'+n]=h.astype(np.float32); o['hut_'+n+'_f']=np.array([x,y,a,x0,y0,s]); print(n,h.shape,float(np.nanmin(h)).__round__(2),float(np.nanmax(h)).__round__(2),'holes',int(np.isnan(h).sum()))
    np.savez(B_+'geo/st_huts_ground.npz',**o)
