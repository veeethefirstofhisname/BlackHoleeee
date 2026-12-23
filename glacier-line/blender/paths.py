"""where to look on a narrow screen: the middle of the interesting part of the picture (0 left, 1 right) while the scene runs.
Keys are (picture, x); cars and train are found from their known ways."""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np
from layout import *
def seen(V,P):
    """points in the picture: x and y from 0 to 1, distance"""
    y,p=np.radians(V['yaw']),np.radians(V['pitch']); F=np.array([np.sin(y)*np.cos(p),np.cos(y)*np.cos(p),np.sin(p)]); R_=np.array([np.cos(y),-np.sin(y),0.]); U=np.cross(R_,F); q=np.asarray(P,float)-np.array(V['eye'],float); z=q@F; f=.5/np.tan(np.radians(V['fov']/2)); zz=np.where(z>.2,z,np.nan)
    return .5+f*(q@R_)/zz,.5-f*(q@U)/zz*W_H,z
W_H=1280/716
def train(V,d0,v,F,k=0): d=np.array([d0+v*f-(0 if k==0 else 15.9+18.9*(k-1)) for f in F]); p=rail(d)[0]; return seen(V,np.c_[p[:,:2],np.full(len(d),RZ+1.8)])
def smooth(K,F,s=14):
    """keys to a soft way: one value for every picture"""
    from scipy.ndimage import gaussian_filter1d
    F=np.asarray(F); K=sorted(K); return gaussian_filter1d(np.interp(F,[k[0] for k in K],[k[1] for k in K]),s,mode='nearest')
def way(name,c,V,N):
    """x for the pictures 0..N-1, or None"""
    F=np.arange(N)
    if name=='bridge':
        x=train(V,*c['train'],F)[0]; x=np.where(np.isfinite(x),x,0); g=int(np.argmax(x<.30)); K=[(0,.80)]+[(f,min(x[f]-.02,.80)) for f in range(40,g,12)]+[(g+16,.225),(g+38,.20),(g+75,.27),(max(N-90,g+80),.27),(N-1,.80)]; return smooth(K,F,10)
    K=dict(street=[(0,.45),(60,.46),(96,.48),(118,.66),(142,.55),(166,.54),(239,.50)],quay=[(0,.32),(40,.36),(80,.46),(120,.46),(150,.40),(166,.39),(199,.58)],village=[(0,.58),(80,.52),(249,.55)],loco=[(0,.70),(36,.72),(58,.58),(72,.44),(86,.44),(104,.56),(150,.60),(300,.60),(322,.52),(346,.56),(max(N-1,360),.70)]).get(name); return smooth(K,F,9) if K else None
if __name__=='__main__':
    from cut import CLIPS
    n=sys.argv[1]; c=CLIPS[n]; V=VIEWS[c['view']]; N=int(sys.argv[2]) if len(sys.argv)>2 else c['n']; F=np.arange(0,N,20)
    if 'train' in c:
        for k in(0,1,8): x,y,z=train(V,*c['train'],F,k); print('vehicle',k,[(int(f),round(float(a),2),round(float(b),2)) for f,a,b,q in zip(F,x,y,z) if q>.3 and -.2<a<1.2])
    else:
        import moves
        for o in moves.load(c['clip']):
            x,y,z=seen(V,[o.at(f)[:3,3]+[0,0,1.] for f in F]); print(o.n,[(int(f),round(float(a),2),round(float(b),2),round(float(q))) for f,a,b,q in zip(F,x,y,z) if q>.3 and -.2<a<1.2])
    w=way(n,c,V,N); print('way',None if w is None else [(int(f),round(float(w[f]),2)) for f in F])
