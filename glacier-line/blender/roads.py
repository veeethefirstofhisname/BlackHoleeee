"""ways for things that drive: smooth lines along the village lanes with the height of the ground, and where a vehicle stands on them"""
import numpy as np
from village import LANES,resample
from terrain import G
from scipy.ndimage import map_coordinates,gaussian_filter1d
_q=np.load(G+'vil.npz')['v']; X0,Y0=_q[0,0,:2]; Zv=_q[...,2]
def gz(x,y): x,y=np.broadcast_arrays(np.asarray(x,float),np.asarray(y,float)); return map_coordinates(Zv,[(y.ravel()-Y0)/.5,(x.ravel()-X0)/.5],order=1,mode='nearest').reshape(x.shape)
class Way:
    """pts: a rough line; off: metres to the right of it (keep to your side of the lane); drives in the order of the points"""
    def __init__(s,pts,off=0.,smooth=2.5,step=.10):
        P=resample(np.c_[np.asarray(pts,float),np.zeros(len(pts))],step)[:,:2]; P=gaussian_filter1d(P,smooth/step,axis=0,mode='nearest'); t=np.gradient(P,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True)
        o=np.interp(np.arange(len(P))*step,*zip(*off)) if isinstance(off,(list,tuple)) else np.full(len(P),float(off)); P=P+np.stack([t[:,1],-t[:,0]],1)*o[:,None]; L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
        s.L=L; s.P=P; s.z=gaussian_filter1d(gz(P[:,0],P[:,1]),.8/step); s.len=L[-1]
    def at(s,d): d=np.asarray(d,float); return np.stack([np.interp(d,s.L,s.P[:,0]),np.interp(d,s.L,s.P[:,1]),np.interp(d,s.L,s.z)],-1)
    def near(s,x,y): return float(s.L[np.argmin(np.hypot(s.P[:,0]-x,s.P[:,1]-y))])
    def stand(s,d,fa,ra,roll=0.):
        """matrix of a vehicle whose own origin is at way distance d, front axle fa ahead of it, rear axle at ra (negative); also the steering angle"""
        f,r=s.at(d+fa),s.at(d+ra); y=f-r; y/=np.linalg.norm(y); n=np.array([y[1],-y[0],0.]); n/=np.linalg.norm(n); z=np.cross(n,y); M=np.eye(4); M[:3,0]=n*np.cos(roll)+z*np.sin(roll); M[:3,1]=y; M[:3,2]=z*np.cos(roll)-n*np.sin(roll); M[:3,3]=r+y*(-ra)
        h=(s.at(d+fa+.25)-s.at(d+fa-.25))[:2]; st=np.arctan2(h[0]*y[1]-h[1]*y[0],h@y[:2]); return M,-float(st)
def turn(w,dJ,A,La,Lb,back=60.,step=.10):
    """way w from its place dJ on, but reached another way: straight from the left up to A, then one even bend (La, Lb: how long it is drawn out at both ends). Also: how far J lies on the new way"""
    J=w.at(dJ)[:2]; g=lambda a:(lambda q:q/np.linalg.norm(q))((w.at(dJ+a+.1)-w.at(dJ+a-.1))[:2]); t,t1,t2=g(0),g(-.5),g(.5); k=np.arctan2(t1[0]*t2[1]-t1[1]*t2[0],t1@t2); A=np.array(A,float); u=np.linspace(0,1,2000)[:,None]; c=lambda *q:sum(v*u**i for i,v in enumerate(q)); n=np.array([-t[1],t[0]])
    P=A*c(1,0,0,-10,15,-6)+J*c(0,0,0,10,-15,6)+np.array([La,0.])*c(0,1,0,-6,8,-3)+t*Lb*c(0,0,0,-4,7,-3)+n*k*Lb**2*c(0,0,0,.5,-1,.5); P=np.concatenate([np.stack([np.arange(A[0]-back,A[0]-.05,step),np.full(len(np.arange(A[0]-back,A[0]-.05,step)),A[1])],1),P]); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; m=int(round(L[-1]/step)); q=np.linspace(0,L[-1],m+1); P=np.stack([np.interp(q,L,P[:,0]),np.interp(q,L,P[:,1])],1); r=Way.__new__(Way); r.P=np.concatenate([P[:-1],w.at(np.arange(dJ,w.len,step))[:,:2]]); r.L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(r.P,axis=0),axis=1))]; r.z=gaussian_filter1d(gz(r.P[:,0],r.P[:,1]),.8/step); r.len=r.L[-1]; return r,float(r.L[len(P)-1])
def pace(keys,f0,d0,fps=25.):
    """distance at every picture for a speed that changes: keys = (picture, metres per second); at picture f0 the vehicle is at d0"""
    from scipy.interpolate import PchipInterpolator; k=np.array(keys,float); F=np.arange(-30,520,.05); V=PchipInterpolator(k[:,0],k[:,1])(np.clip(F,k[0,0],k[-1,0])); D=np.r_[0,np.cumsum((V[1:]+V[:-1])/2*.05)]/fps; D+=d0-np.interp(f0,F,D); return lambda f:float(np.interp(f,F,D))
def lane(n,rev=False): p=LANES[n][1]; return p[::-1] if rev else p
MAIN=lane('main'); PROM=lane('water')
DOWN=Way([(-134,2024),*MAIN[:-1],(-204.0,2232.2),(-199.2,2236.9),(-189,2239.0),*PROM[4:]],off=.62)             # from the hill road through the village and to the right along the lake
UP=Way([*PROM[:3],(-216,2235.9),(-208.4,2233.6),(-206.2,2227),*MAIN[::-1][2:],(-134,2024)],off=.72)              # along the lake from the left and up through the village
ALONG=Way(PROM,off=.75); BACK=Way(PROM[::-1],off=.75); LEFT=Way(lane('left',True),off=.35)
