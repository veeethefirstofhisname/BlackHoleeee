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
class Stand:
    """a person who stands somewhere in a still picture: the weight goes from one leg to the other, the head follows a little later, an arm that points sinks and rises a little. Works on the finished picture.
    box = where the person stands (x0,y0,x1,y1 at 1920 pixels width, y1 = the soles, or the seat of the chair with sit=1), tall = real height in metres, z = distance from the camera, arm = (shoulder x,y, hand x,y); T = length of the loop in seconds"""
    def __init__(s,Z,box,T,tall=1.72,arm=None,seed=1,cm=3.,ix=None,z=None,sit=0):
        H,W=Z.shape; k=W/1920.; x0,y0,x1,y1=[v*k for v in box]; p=int(12*k); s.ok=False; X0,X1,Y0,Y1=max(int(x0)-p,0),min(int(x1)+p,W),max(int(y0)-p,0),min(int(y1)+p,H); s.sl=np.s_[Y0:Y1,X0:X1]; D=Z[s.sl]; yy,xx=np.mgrid[Y0:Y1,X0:X1].astype(np.float32); h=y1-y0; w=x1-x0
        c=(yy>y0+.25*h)&(yy<y0+.55*h)&(xx>x0+.05*w)&(xx<x1-.05*w); n_,e_=np.histogram(D[c][D[c]<60],np.arange(0,60.1,.4)); zc=float(e_[np.argmax(n_)]+.2) if z is None else z; m=(np.abs(D-zc)<.55)&(xx>=x0-2)&(xx<=x1+2)&(yy<=y1)&(yy>=y0-2)
        if ix is not None: m&=ix[s.sl]!=9
        n,lb,st,_=cv2.connectedComponentsWithStats(cv2.dilate(m.astype(np.uint8),np.ones((3,3),np.uint8)),connectivity=8); m&=lb==1+np.argmax(st[1:,4]); m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))>0; s.m=m; s.z=zc
        r=max(3.,6*k); d=cv2.distanceTransform((~m).astype(np.uint8),cv2.DIST_L2,5); w_=np.clip(1-(d-2.5*k)/(2*r),0,1); w_=w_*w_*(3-2*w_); e=np.minimum(np.minimum(xx-X0,X1-1-xx),np.minimum(yy-Y0,Y1-1-yy)); s.w=(cv2.GaussianBlur(w_,(0,0),1.5*k)*np.clip(e/(4*k),0,1)).astype(np.float32)                    # everything right beside the person gives way softly: for so small a movement no outline has to be cut
        s.px=h/tall; s.h=np.clip((y1-yy)/h,0,1.05); s.f=(np.clip(s.h,0,1)**1.3 if sit else np.interp(s.h,[0,.08,.28,.54,.82,1.05],[0,.02,.55,1,.86,.72])).astype(np.float32); s.hd=np.clip((s.h-.855)/.05,0,1); s.xx,s.yy=(xx-X0).astype(np.float32),(yy-Y0).astype(np.float32); s.T=T; g=np.random.default_rng(seed); s.p=g.random(8)*2*np.pi; s.cm=cm; s.arm=None; s.ok=True
        if arm: a=np.array(arm,float).reshape(2,2)*k-[X0,Y0]; d=a[1]-a[0]; L=np.hypot(*d); u=((s.xx-a[0,0])*d[0]+(s.yy-a[0,1])*d[1])/L; v=np.abs(-(s.xx-a[0,0])*d[1]+(s.yy-a[0,1])*d[0])/L; s.arm=(a[0],np.clip(u/(.30*L)-.15,0,1)*np.clip(1.6-v/(.16*L),0,1))
    def shift(s,t):
        """the movement at one moment, in pixels; everything comes back to its start after T seconds"""
        w=2*np.pi*t/s.T; p=s.p; S=lambda q:np.tanh(2.6*np.sin(q+p[0])+.9*np.sin(2*q+p[1]))*.8+.2*np.sin(3*q+p[2]); a=S(w); b=S(w-.35/s.T*2*np.pi)
        dx=s.px*.01*s.cm*(a*s.f+(b-a)*.6*np.clip((s.h-.5)/.4,0,1)); dy=s.px*.006*abs(a)*s.f+s.px*.0025*np.sin(w*max(round(s.T/3.9),1)+p[3])*np.clip((s.h-.6)/.2,0,1)*np.clip((1.02-s.h)/.1,0,1); dx=dx+s.px*.012*np.sin(2*w+p[4])*np.maximum(np.sin(w+p[5]),0)*s.hd
        if s.arm is not None: r=.020*np.sin(w+p[6])+.012*np.sin(3*w+p[7]); (cx,cy),g=s.arm; dx=dx-r*(s.yy-cy)*g; dy=dy+r*(s.xx-cx)*g
        return dx.astype(np.float32),dy.astype(np.float32)
    def __call__(s,Y,t,near=None):
        """near = where something moves past in front: there nothing bends"""
        if not s.ok: return Y
        dx,dy=s.shift(t)
        if near is not None and near[s.sl].any(): q=1-cv2.GaussianBlur(cv2.dilate(near[s.sl].astype(np.uint8),np.ones((5,5),np.uint8)).astype(np.float32),(0,0),2.); dx,dy=dx*q,dy*q
        I=cv2.remap(Y[s.sl].astype(np.float32),s.xx-dx*s.w,s.yy-dy*s.w,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); Y=Y.copy(); Y[s.sl]=np.clip(I,0,255 if Y.dtype==np.uint8 else None).astype(Y.dtype); return Y
