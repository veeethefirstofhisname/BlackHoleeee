"""where lanes meet, the asphalt goes round in a curve, so that a bus or a jeep can turn without running over the grass. args: write"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np; from scipy.spatial import cKDTree
# the two lanes, the middle of the one that is met, radius left and right of it, the place (x0,x1,y0,y1) where the curve may change the ground
ROUND=[('main','water',-204.6,(12.5,6.0),(-224,-190,2216,2236)),('main','left',-204.6,(5.0,.5),(-222,-205,2146.5,2162))]
def corner(X,Y,lane,edge,wob):
    from village import LANES,resample,ss
    P=np.stack([X.ravel(),Y.ravel()],-1); far={}; new,e=lane.copy(),edge.copy()
    def f(n):
        if n not in far: hw,pts=LANES[n]; r=cKDTree(resample(np.c_[pts,np.zeros(len(pts))],.25)[:,:2]).query(P,distance_upper_bound=20)[0].reshape(X.shape); far[n]=np.where(np.isfinite(r),r,99.)-hw
        return far[n]
    for m,n,mid,(rl,rr),(x0,x1,y0,y1) in ROUND:
        a,b=f(m),f(n); R=np.where(X<mid,rl,rr); d=np.maximum(R,np.minimum(a,b))-np.hypot(np.maximum(R-a,0),np.maximum(R-b,0)); d=np.where((X>x0)&(X<x1)&(Y>y0)&(Y<y1),d,99.)
        new=np.maximum(new,1-ss(-.10,.12,d+wob*.10)); e=np.maximum(e,1-ss(.35,1.0,d+wob*.8))
    return new,np.clip(e-new,0,1)
if __name__=='__main__':
    from village import *; G_=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/geo/vil.npz'; import os,shutil
    b=G_[:-4]+'_before.npz'; os.path.exists(b) or shutil.copy(G_,b); q={k:v for k,v in np.load(b,allow_pickle=True).items()}; X,Y=q['v'][...,0].astype(float),q['v'][...,1].astype(float); wob=fbm(X,Y,scale=3.,oct=4,seed=310); l,e=corner(X,Y,q['lane'],q['edge'],wob); inn=np.zeros(X.shape,bool)
    for *_,(x0,x1,y0,y1) in ROUND: inn|=(X>x0)&(X<x1)&(Y>y0)&(Y<y1)
    print('lane grows by',round(float((l-q['lane']).sum()*.25),1),'square metres, elsewhere it changes by',float(np.abs(l-q['lane'])[~inn].max())); q['lane'],q['edge']=l.astype(np.float32),e.astype(np.float32); q['nogrow']=q['nogrow']|(l>.3)
    if 'write' in sys.argv: np.savez(G_,**q); print('written')
