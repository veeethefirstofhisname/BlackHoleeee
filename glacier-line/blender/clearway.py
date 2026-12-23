"""plants never stand where a vehicle drives: hedges and bushes beside the way move back, small plants in it go. args: clip view [write]"""
import sys,types,math; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np, moves; from scipy.spatial import cKDTree
clip,view=sys.argv[1:3]; p=moves.B+f'geo/view_{view}.npz'; q={k:v.copy() for k,v in np.load(p,allow_pickle=True).items()}; O=[o for o in moves.load(clip) if isinstance(o,moves.Drive)]
from scipy.ndimage import map_coordinates
_v=np.load(moves.B+'geo/vil.npz',allow_pickle=True)['v']; ground=lambda x,y:map_coordinates(_v[...,2],[(np.asarray(y)-_v[0,0,1])/.5,(np.asarray(x)-_v[0,0,0])/.5],order=1,mode='nearest')
S=[]                                                                                    # middle line of every vehicle with its half width, a point every 25 cm
for o in O:
    hx,hy,_=o.h
    for f in np.arange(-10,300,1.): M=o.at(f); [S.append((*(M@np.array([0,y,0,1.]))[:2],M[2,3],hx,*M[:2,0])) for y in np.arange(-hy,hy+.01,.4)]
OLD=[]; S=np.array(S); T=cKDTree(S[:,:2]); size=dict(bush=2.15,broad=None,fern=1.0,herbs=.55,flowers=.35,grass=.6,tall=.4,stones=.5); n=0
for k,r0 in size.items():
    A=q.get(k)
    if A is None or not len(A) or r0 is None or('hedge' in sys.argv and k!='bush'): continue
    s_=A[:,4]; d,i=T.query(A[:,:2],distance_upper_bound=6.); ok=np.isfinite(d); g=np.zeros(len(A),bool)
    if k=='bush':
        mv=0
        for j in np.flatnonzero(ok):
            for _ in range(12):
                d_,i_=T.query(A[j,:2]); need=S[i_,3]+r0*s_[j]+.12
                if d_>=need: break
                v=A[j,:2]-S[i_,:2]; v=v/max(np.linalg.norm(v),1e-3); A[j,:2]+=v*(need-d_+.02); g[j]=True
        B0=np.load(p,allow_pickle=True)[k]; A[g,2]+=ground(A[g,0],A[g,1])-ground(B0[g,0],B0[g,1]); OLD+=[B0[g].copy(),A[g].copy()]; d2=T.query(A[:,:2])[0]; print(k,'moved back',int(g.sum()),'of',len(A),'largest step',round(float(np.linalg.norm(A[:,:2]-np.load(p,allow_pickle=True)[k][:,:2],axis=1).max()),2)); q[k]=A; n+=int(g.sum()); print([np.round(a,2).tolist() for a in A[g][:20,:3]])
    else: h=ok&(d<S[np.minimum(i,len(S)-1),3]-.25); print(k,'in the way',int(h.sum()),'of',len(A)); OLD.append(A[h].copy()); q[k]=A[~h]
from layout import VIEWS                                                                  # the part of the picture that changes
V=VIEWS[view]; y_,p_=np.radians(V['yaw']),np.radians(V['pitch']); F=np.array([np.sin(y_)*np.cos(p_),np.cos(y_)*np.cos(p_),np.sin(p_)]); R=np.array([np.cos(y_),-np.sin(y_),0.]); U=np.cross(R,F); FL=.5/np.tan(np.radians(V['fov']/2)); P=[]
for a in np.concatenate(OLD):
    r_=max(1.1*a[4],.35); h_=max(2.4*a[4],.5)
    for dx in(-r_,0,r_):
        for dy in(-r_,0,r_):
            for dz in(0,h_): w=np.array([a[0]+dx,a[1]+dy,a[2]+dz])-V['eye']; z=w@F; z>.5 and P.append((.5+w@R/z*FL,.5-w@U/z*FL*1280/716,z))
LD=np.array([float(v) for v in next((q[3:].split(',') for q in sys.argv if q.startswith('ld=')),(0,0))]); Rk=[]     # shadow per metre of height
for a in np.concatenate(OLD):
    r_=max(1.05*a[4],.35); h_=max(2.0*a[4],.45); Q=[]
    for dx in(-r_,0,r_):
        for dy in(-r_,0,r_):
            for dz,sh in((0,0),(h_,0),(h_,1)):
                w=np.array([a[0]+dx,a[1]+dy,a[2]+dz])-V['eye']
                if sh: w[:2]+=LD*h_; w[2]-=h_
                z=w@F; z>.5 and Q.append((.5+w@R/z*FL,.5-w@U/z*FL*1280/716))
    if len(Q)<9: continue
    Q=np.array(Q); b_=[max(0,Q[:,0].min()),max(0,Q[:,1].min()),min(1,Q[:,0].max()),min(1,Q[:,1].max())]
    if b_[2]-b_[0]>.002 and b_[3]-b_[1]>.002: Rk.append(b_)
ch=True
while ch:                                                                              # neighbours become one rectangle
    ch=False
    for i in range(len(Rk)):
        for j in range(i+1,len(Rk)):
            p_,q_=Rk[i],Rk[j]
            if min(p_[2],q_[2])>max(p_[0],q_[0])-.012 and min(p_[3],q_[3])>max(p_[1],q_[1])-.02: Rk[i]=[min(p_[0],q_[0]),min(p_[1],q_[1]),max(p_[2],q_[2]),max(p_[3],q_[3])]; Rk.pop(j); ch=True; break
        if ch: break
for b_ in Rk: print('RECT',','.join(f'{v:.3f}' for v in b_),'share of the picture',round((b_[2]-b_[0])*(b_[3]-b_[1]),3))
if 'write' in sys.argv: import shutil,os; b=p[:-4]+'_before.npz'; os.path.exists(b) or shutil.copy(p,b); np.savez_compressed(p,**q); print('written',p)
