"""ground between the distant terrain and the raised edge of the village meadow, for the views from the bridge -> geo/apron.npz"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__))); sys.argv=['x']
from scatter import *
FV=np.load(G+'far.npz')['front_v'][...,2]; FN=FV.shape
def farz(x,y): r=np.hypot(x,y); a=np.degrees(np.arctan2(x,y)); return map_coordinates(FV,[np.log(np.maximum(r,121)/120.)/np.log(52000/120.)*(FN[0]-1),(a+46)/92*(FN[1]-1)],order=1,mode='nearest')
v=np.load(G+'vil.npz')['v']; ex=v[0,:,0]; ez=v[:3,:,2].mean(0); xs=np.arange(-470,150.1,4.); d=np.interp(xs,ex,ez)-farz(xs,np.full(len(xs),2056.)); d=gaussian_filter(d,1.5) if 'gaussian_filter' in globals() else np.convolve(np.pad(d,3,'edge'),np.ones(7)/7,'valid'); d*=ss(-470,-440,xs)*ss(150,125,xs)
ys=np.linspace(1890,2058,36); X,Y=np.meshgrid(xs,ys); K=ss(1890,2054,Y); Z=farz(X,Y)+d[None]*K; Z[-1]=np.interp(xs,ex,ez)-.02; Z[0]-=.6; e=np.minimum(X-xs[0],xs[-1]-X); Z-=np.clip(6-e,0,6)*.25
np.savez(G+'apron.npz',v=np.stack([X,Y,Z],-1).astype(np.float32),xs=xs,dz=d); print(X.shape,d.round(1).tolist()[::12])
