"""the trodden path beside the lane at the lakeside: ground and plants. Whoever walks there has solid ground under the feet and not the tall grass of the meadow.
venv/bin/python py/footway.py: takes the plants off it (geo/view_vil_s2.npz, the planting without the path stays in geo/view_vil_s2_nofoot.npz)"""
import sys,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np
from roads import Way,lane
G=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/geo/'; IN,OUT_,END=2.15,3.95,200.6                       # metres from the middle of the lane, end of the path at the quay
C=Way(lane('main')); T_=np.gradient(C.P,axis=0); T_/=np.linalg.norm(T_,axis=1,keepdims=True)
def beside(x,y):
    """distance along the lane and to the right of its middle"""
    from scipy.spatial import cKDTree; x,y=np.asarray(x,float),np.asarray(y,float); j=cKDTree(C.P).query(np.stack([x.ravel(),y.ravel()],-1))[1]; d=np.stack([x.ravel(),y.ravel()],-1)-C.P[j]; return C.L[j].reshape(x.shape),(d[:,0]*T_[j,1]-d[:,1]*T_[j,0]).reshape(x.shape)
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def wave(d,seed): g=np.random.default_rng(seed); return sum(a*np.sin(2*np.pi*d/l+g.uniform(0,6.28)) for a,l in((.10,5.3),(.07,2.6),(.05,1.35)))
def rim(d): return OUT_+wave(d,5)
def spots(x,y,seed,size):
    """soft patches from -1 to 1, about size metres across"""
    from scipy.ndimage import gaussian_filter,map_coordinates; g=np.random.default_rng(seed); N=gaussian_filter(g.normal(size=(480,320)),size*2.); N/=np.abs(N).max()*.6; return np.clip(map_coordinates(N,[np.atleast_1d(np.asarray(y,float)-2150)*4.%479,np.atleast_1d(np.asarray(x,float)+240)*4.%319],order=1),-1,1)
def share(x,y):
    """how much of the ground is path, 0 to 1"""
    d,o=beside(x,y); return ss(IN-.15,IN+.15,o)*(1-ss(rim(d)-.28,rim(d)+.22,o))*ss(150,152,d)*(1-ss(END-.4,END+.4,d))
def ground():
    """inside Blender: the ground of the village gets the path"""
    import bpy
    for o in bpy.data.objects:
        if o.name.split('.')[0]!='near' or 'path' not in o.data.attributes or 'lane' not in o.data.attributes: continue
        n=len(o.data.vertices); v=np.empty(n*3,np.float32); o.data.vertices.foreach_get('co',v); v=v.reshape(-1,3); k=np.flatnonzero((np.abs(v[:,0]+202)<24)&(np.abs(v[:,1]-2205)<44)); s=share(v[k,0],v[k,1])
        for nme,q in(('path',s*(.80+.18*spots(v[k,0],v[k,1],11,1.9))),('edge',s*(.60+.26*spots(v[k,0],v[k,1],12,1.4)))):                       # trodden earth with gravel in it, more here and less there
            a=o.data.attributes[nme].data; p=np.empty(n,np.float32); a.foreach_get('value',p); p[k]=np.maximum(p[k],q); a.foreach_set('value',p)
        o.data.update(); print('footpath:',int((s>.5).sum()),'points of the ground')
def changed():
    """where the picture of the lakeside is another one now: old plants with their shadows, and the path itself"""
    import cv2; from layout import VIEWS; from roads import gz
    V=VIEWS['vil_s2']; E=np.array(V['eye']); y,p=np.radians(V['yaw']),np.radians(V['pitch']); F=np.array([np.sin(y)*np.cos(p),np.cos(y)*np.cos(p),np.sin(p)]); R=np.array([np.cos(y),-np.sin(y),0.]); U=np.cross(R,F); f=960/np.tan(np.radians(V['fov']/2)); L=-np.array([np.sin(np.radians(160)),np.cos(np.radians(160)),0])/np.tan(np.radians(37.)); M=np.zeros((1074,1920),np.uint8)
    pr=lambda P:(lambda q:(960+f*(q@R)/np.maximum(q@F,.6),537-f*(q@U)/np.maximum(q@F,.6),q@F))(P-E); a,b=np.load(G+'view_vil_s2_nofoot.npz'),np.load(G+'view_vil_s2.npz'); t=np.linspace(0,2*np.pi,9)[:-1]; c_=np.stack([np.cos(t),np.sin(t),0*t],-1)
    for k,(r,h) in dict(grass=(.70,.62),flowers=(.12,.40),herbs=(.1,.15)).items():
        A,B_=({tuple(q) for q in v[k].round(4).tolist()} for v in(a,b))
        for q in sorted(A^B_):
            q=np.array(q); g=q[:3]+c_*r*q[4]; u,v,z=pr(np.concatenate([g,g+[0,0,h*q[4]],g+L*h*q[4]]))
            if z.min()>.7: cv2.fillConvexPoly(M,cv2.convexHull(np.stack([u,v],-1).astype(np.int32)),255)
    print('changed',round((M>0).mean()*100,1),'% of the picture'); np.save(G+'foot_changed.npy',M>0)
def plants():
    f,b=G+'view_vil_s2.npz',G+'view_vil_s2_nofoot.npz'
    if not os.path.exists(b): os.link(f,b)
    q=dict(np.load(b,allow_pickle=True)); g=np.random.default_rng(77); new=[]
    for k,R in(('grass',.62),('grass_far',.8),('herbs',.08),('flowers',.10),('bush',.6)):
        a=q[k].copy(); d,o=beside(a[:,0],a[:,1]); on=(o>1.2)&(d>150)&(d<END+.5); e=rim(d); hit=on&(o-R*a[:,4]*.92<e-.10); 
        if k in('grass','grass_far'):
            r=o-e; low=hit&(r>.18); a[low,4]=np.clip(r[low]/(R*1.0),.30,None).clip(None,a[low,4]); drop=hit&~low                    # close to the edge the tufts get smaller, on the path there are none
        else: drop=on&(o<e+.05)
        print(k,len(a),'away',int(drop.sum()),'smaller',int((hit&~drop).sum())); q[k]=a[~drop]
        if k=='grass': gone=a[drop]
    n=0; L=[]                                                                                # short tufts along both rims and a few weeds on the path itself
    for d in np.arange(165,END-.3,.12):
        p=C.at(d); t=T_[int(np.argmin(np.abs(C.L-d)))]; m=np.array([t[1],-t[0]]); mid=float(spots(p[0],p[1],21,1.1)[0])
        for o,pr,s0,s1 in((float(rim(d))+g.normal(.03,.09),.85,.18,.42),(float(rim(d))-.24+g.normal(0,.10),.42,.11,.24),(IN+.06+g.normal(0,.09),.40,.10,.24),(3.02+g.normal(0,.10),.55*max(0.,mid+.15),.09,.17),(g.uniform(IN+.2,OUT_-.2),.05,.07,.13)):
            if g.random()<pr: x,y=p[:2]+m*o+t*g.uniform(-.07,.07); L.append((x,y,0,g.choice([4,0,2,1]),g.uniform(s0,s1),g.uniform(-3.14,3.14),0,0))
    L=np.array(L,np.float32); from roads import gz; L[:,2]=gz(L[:,0],L[:,1])-.012; q['grass']=np.concatenate([q['grass'],L.astype(q['grass'].dtype)]); H=[]
    for d in np.arange(166,END-.5,.42):
        p=C.at(d); t=T_[int(np.argmin(np.abs(C.L-d)))]; m=np.array([t[1],-t[0]]); o=float(rim(d))+g.normal(-.02,.12) if g.random()<.6 else IN+.2+g.normal(0,.1); x,y=p[:2]+m*o; H.append((x,y,0,g.integers(5,13),g.uniform(.7,1.3),g.uniform(-3.14,3.14),0,0))
    H=np.array(H,np.float32); H[:,2]=gz(H[:,0],H[:,1])-.004; q['herbs']=np.concatenate([q['herbs'],H.astype(q['herbs'].dtype)]); print('short tufts',len(L),'weeds',len(H)); np.savez(G+'tmp_view.npz',**q); os.replace(G+'tmp_view.npz',f)
if __name__=='__main__': plants(); changed()
