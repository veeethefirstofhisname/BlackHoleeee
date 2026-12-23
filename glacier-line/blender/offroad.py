"""plants that stood where the road is wide now go away (all views of the village). args: [write]"""
import sys; import numpy as np; B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/geo/'
from scipy.ndimage import distance_transform_edt,map_coordinates
a,b=(np.load(B+f,allow_pickle=True) for f in('vil_before.npz','vil.npz')); v=b['v']; X0,Y0=v[0,0,:2]; new=(b['lane']>.3)&~(a['lane']>.3); D=distance_transform_edt(~new)*.5; at=lambda P:map_coordinates(D,[(P[:,1]-Y0)/.5,(P[:,0]-X0)/.5],order=1,mode='nearest')
room=dict(bush=1.15,broad=.6,near_trees=.8,herbs=.30,flowers=.15,grass=.25,tall=.25,fern=.5)
for n in('vil_s1','vil_s2','village'):
    p=B+f'view_{n}.npz'; q={k:w.copy() for k,w in np.load(p,allow_pickle=True).items()}
    for k,r in room.items():
        A=q.get(k)
        if A is None or not len(A): continue
        d=at(A); s=A[:,4] if k=='bush' else np.ones(len(A)); h=d<r*s+(.05 if k!='grass' else 0); 
        if h.any(): print(n,k,'out',int(h.sum()),'of',len(A),[np.round(c,1).tolist() for c in A[h][:6,:2]]); q[k]=A[~h]
    if 'write' in sys.argv: np.savez_compressed(p,**q); print('written',p)
