"""how loud train and cars are for the place of the camera, picture by picture; for the page (sound made on the spot) and for the film."""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np
from layout import *
def train(eye,d0,v,F,ref=15.,coaches=8,span=None):
    """eye: (x,y,z). rolling noise falls with the distance; what is still inside the mountain can hardly be heard"""
    E=np.array(eye,float); O=[]
    for f in F:
        s=0.
        for k in range(coaches+1):
            c=d0+v*f-(0 if k==0 else 15.9+18.9*(k-1)); h=6.4 if k==0 else 9.2; q=c+np.linspace(-h,h,7); p=rail(q)[0]; r=np.sqrt(((np.c_[p[:,:2],np.full(7,RZ+1.)]-E)**2).sum(1)); o=np.clip((q+4.)/10.,0,1)**1.5*.97+.03; s+=np.mean((ref/np.maximum(r,3.))**2*o**2)*(1.7 if k==0 else 1.)
        O.append(s)
    return np.sqrt(np.array(O))
def cars(clip,eye,F):
    """engines and tyres: per vehicle (name, level engine, level tyres, side -1..1)"""
    import moves; L=moves.load(clip); E=np.array(eye,float); O=[]
    for o in L:
        if not isinstance(o,moves.Drive): continue
        P=np.array([o.at(f)[:3,3] for f in F]); r=np.sqrt(((P-E)**2).sum(1)); g=1.6 if o.n=='bus_body' else 1.25 if o.n=='jeep_body' else .8; O.append((o.n,g*6./np.maximum(r,3.),5./np.maximum(r,2.5),P))
    return O
def keys(name,c,V,F):
    """what the page needs for one place"""
    if 'train' in c: d0,v=c['train']; F=np.where(np.asarray(F)>=900,np.asarray(F)-1000,F); return {'train':np.clip(train(V['eye'],d0,v,F)**.8*.55,0,1)}
    if 'clip' in c:
        L=cars(c['clip'],V['eye'],F); return {'motor':np.clip(np.sqrt(sum(m**2 for _,m,_,_ in L))*.42,0,.6),'tyre':np.clip(np.sqrt(sum(t**2 for _,_,t,_ in L))*.13,0,.22)}
    return {}
