"""single stalks of grass between the camera and the train.
A stalk is thinner than two pixels, and the few rays of the train's own layer cut it into dots. How much of a pixel it covers is learned from all the pictures in which the train stands
behind it, further down from the object numbers of the still picture, and evened out along the stalk. Then train, shadow and ground are taken from beside the stalk and laid behind it as a whole."""
import os,glob,numpy as np,cv2,OpenEXR
from layout import *
KW=dict(borderMode=cv2.BORDER_REPLICATE)
def along(I,sg,n,m=None,by=None):
    """evens out a picture of stalks along the stalks themselves, which stand upright or lean a little. m: how much a pixel counts, by: the picture that shows which way the lines run"""
    h,w=I.shape[:2]; v=cv2.GaussianBlur(I if by is None else by,(0,0),1.); gx,gy=cv2.Sobel(v,cv2.CV_32F,1,0),cv2.Sobel(v,cv2.CV_32F,0,1); J=[cv2.GaussianBlur(u,(0,0),4.5) for u in(gx*gx,gx*gy,gy*gy)]; th=.5*np.arctan2(2*J[1],J[0]-J[2])+np.pi/2; e=np.where(np.sin(th)<0,-1,1); th=np.clip(np.arctan2(np.cos(th)*e,np.sin(th)*e),-.6,.6); dx,dy=np.sin(th).astype(np.float32),np.cos(th).astype(np.float32); yy,xx=np.mgrid[0:h,0:w].astype(np.float32); m=np.ones((h,w),np.float32) if m is None else m; o=np.zeros((h,w),np.float32); u=o.copy()
    for j in range(-n,n+1): e=np.exp(-.5*(j/sg)**2); q=xx+j*dx,yy+j*dy; o+=e*cv2.remap(I*m,*q,cv2.INTER_LINEAR,**KW); u+=e*cv2.remap(m,*q,cv2.INTER_LINEAR,**KW)
    return np.clip(o/np.maximum(u,1e-3),0,1)
def slope(s,y,x):
    """how the track and everything on the train runs through these pixels: rise in rows per column"""
    D=s.D[y,x].astype(float); E=s.E.astype(float); r0=np.hypot(*(E[:2]-np.array(CC,float))); Rs=R-1.35 if r0<R else R+1.35; e=E[:2]-np.array(CC,float); a=(D[:,:2]**2).sum(1); b=(D[:,:2]*e).sum(1); c=(e**2).sum()-Rs**2; q=np.maximum(b*b-a*c,0)**.5; h=np.where((-b-q)/a>.05,(-b-q)/a,(-b+q)/a); X=E+D*h[:,None]; t=np.stack([-(X[:,1]-CC[1]),X[:,0]-CC[0],0*h],1)/Rs
    def at(P): v=P-E; z=v@s.F; return s.FL*(v@s.R)/z,-s.FL*(v@s.U)/z
    (x0,y0),(x1,y1)=at(X),at(X+.05*t); return np.clip((y1-y0)/np.where(abs(x1-x0)<1e-6,1e-6,x1-x0),-.9,.9).astype(np.float32)
def beside(free,y,x,g,far=11):
    """the nearest pixel without a stalk to the left and to the right, looked for along the track"""
    h,w=free.shape; O=[]
    for e in(-1,1):
        d=np.full(len(y),far); done=np.zeros(len(y),bool)
        for n in range(2,far+1): i,j=np.clip(np.round(y+e*n*g).astype(int),0,h-1),np.clip(x+e*n,0,w-1); k=free[i,j]&~done; d[k]=n; done|=k
        O.append(d)
    l,r=O; return np.clip(x-l,0,w-1),y-l*g,np.clip(x+r,0,w-1),y+r*g,(l/(l+r)).astype(np.float32)
def pick(I,x,y):
    """values at whole columns and broken rows"""
    y=np.clip(y,0,I.shape[0]-1.001); i=y.astype(int); w=(y-i).astype(np.float32); w=w if I.ndim==2 else w[:,None]; return I[i,x]*(1-w)+I[i+1,x]*w
def learn(s,far,cutpx):
    p=s.dir+'blades.npz'; W,H=s.W,s.H
    if not os.path.exists(p):
        g=(s.ix==9)&(s.Z<far); y,x=np.nonzero(cv2.dilate(g.astype(np.uint8),np.ones((5,5),np.uint8))); sl=np.s_[y.min():y.max()+1,x.min():x.max()+1]; oy,ox=sl[0].start,sl[1].start; N=(cv2.dilate(g[sl].astype(np.uint8),np.ones((3,3),np.uint8))==0).astype(np.float32); bn=cv2.blur(N,(21,9)); S=np.zeros(N.shape,np.float32); n=S.copy()
        for q in sorted(glob.glob(s.dir+'[0-9][0-9][0-9][0-9].npy')):
            b=np.atleast_2d(np.load(q))[0]; f=OpenEXR.File(q[:-4]+'.exr',separate_channels=True); a=[v.pixels for u in f.parts for k,v in u.channels.items() if k.endswith('Combined.A')][0].astype(np.float32); y0,x0=min(max(H-cutpx(b[1],H)-a.shape[0],0),H-a.shape[0]),min(max(cutpx(b[0],W),0),W-a.shape[1]); T=np.ones((H,W),np.float32); T[y0:y0+a.shape[0],x0:x0+a.shape[1]]=1-np.clip(a,0,1); T=T[sl]
            full=(cv2.blur(T*N,(21,9))/np.maximum(bn,1e-3)<.012)&(bn>.12); S+=T*full; n+=full                  # the train stands behind this place without a gap: what still shows is the stalk
        ok=(n>0).astype(np.float32); a=np.where(n>0,S/np.maximum(n,1),0).astype(np.float32); A1=along(a,4.2,10,ok); one=(A1>.012)&(cv2.blur(ok,(3,9))>.25)
        A2=along(g[sl].astype(np.float32),6.,14); two=(A2>.03)&~one; A=np.where(one,A1,A2)                      # the object number of a pixel comes from one ray: evened out it tells how much of the pixel is stalk
        P=s.PC[sl][...,:3]; free=cv2.dilate(np.where(cv2.blur(ok,(3,9))>.25,A1*2.5,A2),np.ones((1,3),np.uint8))<.03; y,x=np.nonzero(one|two); G_=slope(s,y+oy,x+ox); xl,yl,xr,yr,k=beside(free,y,x,G_); dense=free[np.clip(np.round(yl).astype(int),0,P.shape[0]-1),xl]|free[np.clip(np.round(yr).astype(int),0,P.shape[0]-1),xr]; on=one[y,x]; keep=on|dense
        k_=k[:,None]; G=pick(P,xl,yl)*(1-k_)+pick(P,xr,yr)*k_; al=A[y,x]; st=np.zeros(P.shape,np.float32); wt=np.zeros(P.shape[:2],np.float32); st[y,x]=np.maximum(P[y,x]-(1-al[:,None])*G,0)*on[:,None]; wt[y,x]=al*on; c=cv2.GaussianBlur(st,(0,0),18.)/np.maximum(cv2.GaussianBlur(wt,(0,0),18.),1e-4)[...,None]; hue=np.median(c[y,x][on],0); c=np.where(on[:,None],c[y,x],hue)
        t_=p[:-4]+f'_{os.getpid()}.npz'; q=dict(y=y+oy,x=x+ox,xl=xl+ox,yl=(yl+oy).astype(np.float32),xr=xr+ox,yr=(yr+oy).astype(np.float32),k=k,a=al,c=c.astype(np.float32)); np.savez(t_,**{n_:v[keep] for n_,v in q.items()}); os.replace(t_,p); print(s.name,'stalks learned from the train',int(on.sum()),'from the still picture',int((keep&~on).sum()))
    q=np.load(p); return {k:q[k] for k in q.files}
def plain(Q,C):
    """the light of the ground beside every stalk before the shadow of the train falls there"""
    return [pick(C,Q['x'+k],Q['y'+k])[:,:3].mean(1) for k in 'lr']
def clear(Q,L,C,B0):
    """the train and its shadow are taken from beside the stalk and laid behind it, the stalk keeps its own light"""
    O=[]; y,x,k,a,S_=(Q[q] for q in('y','x','k','a','c')); k_=k[:,None]; a_=a[:,None]; Gl,Gr=(pick(C,Q['x'+q],Q['y'+q])[:,:3] for q in 'lr'); G=Gl*(1-k_)+Gr*k_; dark=np.maximum(1-Gl.mean(1)/np.maximum(B0[0],1e-6),1-Gr.mean(1)/np.maximum(B0[1],1e-6)); bs=np.clip((dark-.25)/.3,0,1);                                 # only in the real shadow: where the train merely takes a little sky light the ground stays as it is
    Tn=np.ones(len(y),np.float32); bn=bs.copy()
    for sl,T,c,z in L:
        y0,x0=sl[0].start,sl[1].start; h,w=T.shape; u=(y>=y0)&(y<y0+h)&(x>=x0)&(x<x0+w)
        if u.any():
            T0,c0=T,c; T,c=T.copy(),c.copy(); j,i=y[u]-y0,x[u]-x0; get=lambda I:pick(I,np.clip(Q['xl'][u]-x0,0,w-1),Q['yl'][u]-y0)*(1-(k[u] if I.ndim==2 else k_[u]))+pick(I,np.clip(Q['xr'][u]-x0,0,w-1),Q['yr'][u]-y0)*(k[u] if I.ndim==2 else k_[u]); Ti,ci=get(T0),get(c0); b=np.maximum(np.clip((1-Ti)*5-.02,0,1),bs[u]); g=a[u]
            T[j,i]=T[j,i]*(1-b)+(g+(1-g)*Ti)*b; c[j,i]=c[j,i]*(1-b[:,None])+((1-g)*b)[:,None]*ci; Tn[u]=Ti; bn[u]=b
        O.append((sl,T.astype(np.float32),c.astype(np.float32),z))
    P=(S_*a_+((1-a)*Tn)[:,None]*G)/np.maximum(a+(1-a)*Tn,1e-3)[:,None]; bn=bn[:,None]; C=C.copy(); C[y,x,:3]=C[y,x,:3]*(1-bn)+P*bn; return O,C
