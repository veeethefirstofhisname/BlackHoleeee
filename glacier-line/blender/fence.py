"""the railing between the camera and the train, worked out from its own measures. In the layer of the masts a post close by, drawn soft by the open shutter, and a mast behind the train can lie in the same point of the picture. The renderer
gives such a point one distance only, now that of the post, now that of the mast, so the post got a ragged edge and lost its half. How much of every point the near railing covers can be told exactly: posts 48 mm thick every 2.06 m, three bars."""
import numpy as np, cv2
from layout import *
PITCH=L_ARC/SPANS; LOW=RZ-.69; K_=3; SH=6
def P(s,n,z): s=np.atleast_1d(np.asarray(s,float)); p,_,nn=rail(s); return np.concatenate([p+nn*n,np.full((len(s),1),float(z))],1)
def side(n): p,_,nn=rail([60.]); return float(np.hypot(*(p[0]+nn[0]*n-CC)))                                    # how far from the middle of the curve
POSTS={sg:np.arange(-2.6,(L_ARC+3.0 if sg<0 else WALL_END-.3),PITCH/11) for sg in(-1,1)}; BARS=((1.08,.024),(.72,.017),(.37,.017)); MASTS=np.array([3.]+[k*PITCH for k in range(1,SPANS+1)]+[L_ARC+PITCH*k for k in(1,2,3,4)])
def look(a,X,FL,W,H): q=X-a[0]; z=q@a[1]; zz=np.maximum(z,.05); return np.stack([FL*(q@a[2])/zz+W/2,H/2-FL*(q@a[3])/zz],-1),z
def strip(I,A,B,wa,wb):
    """a bar from A to B in the picture, wa and wb: half its width at both ends"""
    d=B-A; L=np.linalg.norm(d,axis=-1,keepdims=True); m=np.stack([-d[:,1],d[:,0]],-1)/np.maximum(L,1e-6); Q=np.stack([A+m*wa[:,None],B+m*wb[:,None],B-m*wb[:,None],A-m*wa[:,None]],1); H,W=I.shape
    ok=((Q[...,0].max(1)>-9)&(Q[...,0].min(1)<W/K_+9)&(Q[...,1].max(1)>-9)&(Q[...,1].min(1)<H/K_+9)&(np.abs(Q).max((1,2))<2e4)); Q=np.round((Q[ok]*K_-.5)*(1<<SH)).astype(np.int32)
    for q in Q: cv2.fillConvexPoly(I,q,255,cv2.LINE_8,SH)
def draw(I,J,a,sg,FL,W,H,fat=0.):
    """one moment: posts and foot plates into I, bars into J"""
    n=sg*2.17; s=POSTS[sg]; u,z=look(a,P(s,n,LOW),FL,W,H); v,y=look(a,P(s,n,LOW+1.08),FL,W,H); k=(z>.8)&(y>.8); w=lambda r,z:np.maximum(r*FL/z-.5/K_,.17)+fat; strip(I,u[k],v[k],w(.024,z[k]),w(.024,y[k]))
    b=P(s[k],n,LOW+.013); _,t,nn=rail(s[k]); e=np.zeros((len(b),1)); t,nn=np.concatenate([t,e],1),np.concatenate([nn,e],1); A,za=look(a,b-t*.075,FL,W,H); C,zc=look(a,b+t*.075,FL,W,H); near_,_=look(a,b+nn*.075,FL,W,H); far_,_=look(a,b-nn*.075,FL,W,H); h=np.abs((near_-far_)[:,1])/2; g=(za>.8)&(zc>.8); strip(I,A[g],C[g],h[g]+fat,h[g]+fat)
    sr=np.arange(-2.6,s[-1]+PITCH/11,.4)
    for h,r in BARS:
        u,z=look(a,P(sr,n,LOW+h),FL,W,H); k=(z[:-1]>.8)&(z[1:]>.8); strip(J,u[:-1][k],u[1:][k],w(r,z[:-1][k]),w(r,z[1:][k]))
def cover(basis,name,f,W,H,FL,n=16):
    """share of every point that the near railing covers while the shutter is open, the same for its bars alone; where masts and the far railing may stand"""
    U,B=np.zeros((2,H,W),np.float32); F=np.zeros((H,W),bool); sg=1 if side(2.17)<side(-2.17) else -1; sm=lambda I:cv2.resize(I,(W,H),interpolation=cv2.INTER_AREA).astype(np.float32)/255
    for i in range(n):
        a=basis(name,f-.25+.5*(i+.5)/n); I=np.zeros((H*K_,W*K_),np.uint8); J=I.copy(); draw(I,J,a,sg,FL,W,H); U+=sm(np.maximum(I,J)); B+=sm(J)
        if i in(0,n//2,n-1):
            I=np.zeros((H,W),np.uint8); Q=I.copy()
            q=np.zeros((H*K_,W*K_),np.uint8); draw(q,q,a,-sg,FL,W,H,fat=1.); x=-sg*2.52; u,z=look(a,P(MASTS,x,RZ-2.35),FL,W,H); v,y=look(a,P(MASTS,x,RZ+7.95),FL,W,H); k=(z>.8)&(y>.8); strip(q,u[k],v[k],.11*FL/z[k]+1.5,.11*FL/y[k]+1.5); F|=sm(q)>0
    return U/n,B/n,cv2.dilate(F.astype(np.uint8),np.ones((3,5),np.uint8))>0,sg
def depth(a,r,W,H,FL):
    """distance to an upright wall round the middle of the curve, for every point of the picture"""
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32); D=a[1][:2]+a[2][:2]*((xx+.5-W/2)/FL)[...,None]+a[3][:2]*((H/2-yy-.5)/FL)[...,None]; e=a[0][:2]-CC; A=(D*D).sum(-1); b=(D*e).sum(-1); q=np.sqrt(np.maximum(b*b-A*(e@e-r*r),0)); return ((-b+q)/A).astype(np.float32)
def fill(ok,C):
    d,l=cv2.distanceTransformWithLabels((~ok).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); ix=np.zeros(l.max()+1,np.int64); ix[l[ok]]=np.flatnonzero(ok); return C.reshape(-1,C.shape[-1])[ix[l]]
def part(basis,name,f,M,z,Z,FL):
    """M, z: the layer and its distances, Z: how far the picture behind it is. Gives both back with the near railing standing clear of what the train and the deck hide"""
    H,W=z.shape; a=basis(name,f); U,B,F,sg=cover(basis,name,f,W,H,FL); zn,zf=depth(a,side(sg*2.17),W,H,FL),depth(a,side(-sg*2.17),W,H,FL); A=np.clip(M[...,3],0,1); near=U>.012; hid=Z<zf*.995-.05; c=near&F&hid; M,z=M.copy(),z.copy(); z[near&(A>.004)]=zn[near&(A>.004)]
    ring=(cv2.dilate(near.astype(np.uint8),np.ones((7,7),np.uint8))>0)&F&hid&~near; M[ring]=0; z[ring]=1e9                              # the mast behind the train must not shine through at the rim of the post
    if c.any():
        q=M[...,:3]/np.maximum(A,.05)[...,None]; free=~F&(A>.15); solid=near&(B>.97); pb,pp=solid|(free&(B>.55*cv2.dilate(B,np.ones((5,5),np.uint8)))&(B>.3)&(cv2.dilate(B,np.ones((5,5),np.uint8))<.97)),free&(U>.2)&(B<.02); kb=fill(pb,q) if pb.any() else q; kp=fill(pp,q) if pp.any() else q; kb,kp=cv2.blur(kb,(5,1)),cv2.blur(kp,(3,5)); t=(B/np.maximum(U,1e-4)).clip(0,1)[...,None]; C=np.dstack([(kb*t+kp*(1-t))*U[...,None],U]); C[solid]=M[solid]; M[c]=C[c]; z[c]=zn[c]              # the middle of a bar hides everything behind it: there the rendered colour is right
    return M,z,c
