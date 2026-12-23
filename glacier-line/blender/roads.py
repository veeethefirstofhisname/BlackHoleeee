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
def lane(n,rev=False): p=LANES[n][1]; return p[::-1] if rev else p
MAIN=lane('main'); PROM=lane('water')
DOWN=Way([(-134,2024),*MAIN[:-1],(-203.2,2232.4),(-197.5,2236.6),(-188,2238.6),*PROM[4:]],off=.62)             # from the hill road through the village and to the right along the lake
UP=Way([*PROM[:3],(-216,2235.9),(-208.4,2233.6),(-206.2,2227),*MAIN[::-1][2:],(-134,2024)],off=.72)              # along the lake from the left and up through the village
ALONG=Way(PROM,off=.75); BACK=Way(PROM[::-1],off=.75); LEFT=Way(lane('left',True),off=.35)
