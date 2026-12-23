"""passengers are never quite still: the train rocks them a little and everyone moves a bit on their own. Each person is a layer: what is behind them stays, the colours at the rim are carried on so that no gap opens.
use: a=Alive(index pass, depth, focal length in pixels); Y=a.move(X, t) with any number of channels"""
import numpy as np,cv2
def _near(m):
    """for every pixel the nearest one of m"""
    lb=cv2.distanceTransformWithLabels((~m).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)[1]; u=np.zeros(lb.max()+1,np.int64); r=np.flatnonzero(m.ravel()); u[lb.ravel()[r]]=r; return u[lb.ravel()].reshape(m.shape)
class Alive:
    def __init__(s,ix,Z,FL,first=20,mm=9.,seed=3):
        s.P=[]; H,W=ix.shape; g=np.random.default_rng(seed); ix=np.round(ix).astype(int); s.FL=FL
        one=[]
        for i in sorted(set(np.unique(ix))):                                                 # the same figure can sit in two places: every patch that hangs together at one depth is a person
            if i<first or i>400: continue
            m=ix==i; lo,hi=Z[m].min(),Z[m].max(); cut=[lo-1]+[float(v) for v in np.arange(lo+.9,hi,.9) if not (np.abs(Z[m]-v)<.12).any()]+[hi+1]
            for a_,b_ in zip(cut[:-1],cut[1:]):
                u=m&(Z>a_)&(Z<=b_); n,lb=cv2.connectedComponents(cv2.dilate(u.astype(np.uint8),np.ones((9,9),np.uint8))); one+=[(i,u&(lb==j)) for j in range(1,n)]
        for i,m in one:
            m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))>0
            if m.sum()<60*(W/640)**2: continue
            yy,xx=np.nonzero(m); z=float(np.median(Z[m])); k=FL/max(z,.3); a=mm*.001*k                      # millimetres at the head, in pixels
            if a<.15: continue
            p=int(min(30*W/1920+3*a,60)); y0,y1,x0,x1=max(yy.min()-p,0),min(yy.max()+p+1,H),max(xx.min()-p,0),min(xx.max()+p+1,W); sl=np.s_[y0:y1,x0:x1]; q=m[sl]; top=yy.min(); lean=min(max(float(yy.max()-top),1.),.62*k)          # from the head down to the hips
            r=max(int(np.ceil(a*1.6))+2,3); K=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)); zone=cv2.dilate(q.astype(np.uint8),K)>0; behind=(Z[sl]>z*.55+.0*Z[sl])&(~q); front=(~q)&(Z[sl]<z-.12)&zone                        # tables, arm rests and people in front stay where they are
            wide=cv2.dilate(q.astype(np.uint8),np.ones((3,3),np.uint8))>0; bg=~wide&~front&behind
            if not bg.any(): continue
            Y=np.mgrid[y0:y1,x0:x1][0]; w=np.clip(1-(Y-top)/lean,0,1)**1.25; s.P.append(dict(i=int(i),sl=sl,a=a,z=z,w=w.astype(np.float32),wo=np.flatnonzero((~q&zone).ravel()),wj=_near(q)[~q&zone],bo=np.flatnonzero((wide&~front).ravel()),bj=_near(bg)[wide&~front],m=cv2.GaussianBlur(q.astype(np.float32),(0,0),.55),f=cv2.GaussianBlur(cv2.dilate(front.astype(np.uint8),np.ones((2,2),np.uint8)).astype(np.float32),(0,0),.5),zone=cv2.GaussianBlur(zone.astype(np.float32),(0,0),.8),h=g.uniform(0,6.28,5),u=g.uniform(.8,1.25,5),big=g.uniform(.7,1.25)))
        s.P.sort(key=lambda p:-p['z'])                                                       # far people first
    def way(s,p,t):
        """how far the head is from its rest, in shares of the full swing: the rocking of the coach, the same for all but not quite at once, and slow moves of their own"""
        h,u=p['h'],p['u']; roll=.50*np.sin(2*np.pi*.62*t+.35*np.sin(h[0]))+.28*np.sin(2*np.pi*1.17*t+1.1+.5*np.sin(h[1])); own=.62*np.sin(2*np.pi*.125*u[2]*t+h[2])+.30*np.sin(2*np.pi*.29*u[3]*t+h[3]); up=.16*np.sin(2*np.pi*1.45*t+.4*np.sin(h[0]))+.10*np.sin(2*np.pi*.25*u[4]*t+h[4]); return (roll+own)*p['big'],up*p['big']
    def move(s,X,t):
        X=np.atleast_3d(X).astype(np.float32).copy(); n=X.shape[-1]
        for p in s.P:
            C=X[p['sl']]; h,w=C.shape[:2]; L=C.copy(); F=L.reshape(-1,n); F[p['wo']]=F[p['wj']]; G=C.copy(); Q=G.reshape(-1,n); Q[p['bo']]=C.reshape(-1,n)[p['bj']]; dx,dy=s.way(p,t); yy,xx=np.mgrid[0:h,0:w].astype(np.float32); mx,my=xx-np.float32(dx*p['a'])*p['w'],yy-np.float32(dy*p['a'])*p['w']
            r=lambda A,i=cv2.INTER_CUBIC:(lambda q:q if q.ndim==A.ndim else q[...,None])(np.dstack([cv2.remap(A[...,j:j+4],mx,my,i,borderMode=cv2.BORDER_REPLICATE) for j in range(0,A.shape[-1],4)]) if A.ndim==3 else cv2.remap(A,mx,my,i,borderMode=cv2.BORDER_REPLICATE))
            a=r(p['m'],cv2.INTER_LINEAR)[...,None]; Y=np.maximum(r(L),0)*a+G*(1-a); k=(p['zone']*(1-p['f']))[...,None]; X[p['sl']]=C*(1-k)+Y*k
        return X
