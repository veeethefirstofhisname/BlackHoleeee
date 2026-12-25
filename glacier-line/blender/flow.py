"""where water and clouds move in a finished picture: velocity per pixel for the living picture. args: view scene.exr out.png [full = as large as the picture] [at=picture of a ride]"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np,cv2,OpenEXR; from scipy.spatial import cKDTree; from scipy.ndimage import gaussian_filter
from layout import *
G=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/geo/'; view,exr,out=sys.argv[1:4]; V=VIEWS[view]
for q in sys.argv[4:]:                                                                  # at=picture: a view that rides along, with the camera where it is then
    if q.startswith('at='): e_,y_,p_,_=ridecam(view,int(q[3:])); V=dict(V,eye=tuple(e_),yaw=float(y_),pitch=float(p_))
def rd(p):
    f=OpenEXR.File(p,separate_channels=True); d={}
    for q in f.parts: d.update({k:v.pixels.astype(np.float32) for k,v in q.channels.items()})
    return d
S=rd(exr); K=lambda s:S[[k for k in S if k.endswith(s)][0]]; A=np.clip(K('Combined.A'),0,1); Z=K('Depth.Z') if any(k.endswith('Depth.Z') for k in S) else K('Depth.V'); H,W=A.shape; sc=1 if 'full' in sys.argv else max(1,round(W/1280)); ix_=[k for k in S if 'IndexOB' in k or 'Object Index' in k]; IX=np.round(S[ix_[0]][sc//2::sc,sc//2::sc]).astype(int) if ix_ else None; IX=np.where(IX>=60,0,IX) if ix_ else None; Z=Z[sc//2::sc,sc//2::sc]; A=A[sc//2::sc,sc//2::sc]; h,w=Z.shape
E=np.array(V['eye']); ya,pi=np.radians(V['yaw']),np.radians(V['pitch']); F=np.array([np.sin(ya)*np.cos(pi),np.cos(ya)*np.cos(pi),np.sin(pi)]); R=np.array([np.cos(ya),-np.sin(ya),0.]); U=np.cross(R,F); f=w/2/np.tan(np.radians(V['fov']/2))
def proj(P): q=P-E; z=q@F; return np.stack([w/2+f*(q@R)/z,h/2-f*(q@U)/z],-1),z
u,v=np.meshgrid(np.arange(w)+.5,np.arange(h)+.5); D=F+R*((u-w/2)/f)[...,None]+U*((h/2-v)/f)[...,None]; X=E+D*np.minimum(Z,6e4)[...,None]            # Depth is measured along the axis of the lens
vel=np.zeros((h,w,2),np.float32); lake=np.zeros((h,w),np.float32); wt=np.zeros((h,w),np.float32)
if V.get('ground')!='vil':
    q=np.load(G+'water.npz'); s=q['vel']; T=cKDTree(s[:,2:4]); m=(X[...,0]>-20)&(X[...,0]<90)&(X[...,1]>12)&(X[...,1]<420)&(Z<600); P=X[m]; d,i=T.query(P[:,:2],k=6,distance_upper_bound=1.2); ok=np.isfinite(d).all(1); i=np.where(np.isfinite(d),i,0); near=(IX[m]==7) if IX is not None else np.abs(P[:,2]-s[i,4].mean(1))<.55; ok&=near; ww=1/(d+.15); ww=np.where(np.isfinite(ww),ww,0); ww/=ww.sum(1,keepdims=True)+1e-9; vv=(s[i,:2]*ww[...,None]).sum(1); a=np.where(ok[:,None],vv,0); p0,_=proj(P); p1,_=proj(P+np.c_[a*.05,-np.linalg.norm(a,axis=1)*.05*.06]); r=np.zeros((h,w,2),np.float32); r[m]=(p1-p0)/.05; k=np.zeros((h,w),np.float32); k[m]=ok; vel+=r; wt=np.maximum(wt,k)
    fl=q['fall']; a,b=fl[:,:-1].reshape(-1,3),fl[:,1:].reshape(-1,3); pa,za=proj(a); pb,_=proj(b); x,y=pa[:,0].astype(int),pa[:,1].astype(int); k=(x>=0)&(x<w)&(y>=0)&(y<h)&(za>1); x,y,za,pa,pb=x[k],y[k],za[k],pa[k],pb[k]; vis=za<Z[y,x]+2.2; x,y,dv=x[vis],y[vis],(pb-pa)[vis]; sp=np.zeros((h,w)); sv=np.zeros((h,w,2)); np.add.at(sp,(y,x),1); np.add.at(sv,(y,x),dv); g=lambda a_:gaussian_filter(a_,1.6); den=g(sp); fv=np.stack([g(sv[...,c]) for c in(0,1)],-1)/np.maximum(den,1e-4)[...,None]; n=np.linalg.norm(fv,axis=-1,keepdims=True); fv=fv/np.maximum(n,1e-6)*np.clip(n*0+1,0,1); k=np.clip(den*6,0,1).astype(np.float32); sp_=60*(f/900); vel=vel*(1-k[...,None])+fv*sp_*k[...,None]; wt=np.maximum(wt,k)
lk=(np.abs(X[...,2])<.6+.0009*np.minimum(Z,2e4))&(A>.5)&(X[...,1]>(2240 if view!='village' else 2200)); lake=lk*np.clip(1.1-np.hypot(X[...,0]-E[0],X[...,1]-E[1])/9000,.12,1)
lake=lake*np.clip((cv2.distanceTransform(cv2.copyMakeBorder(lk.astype(np.uint8),1,1,1,1,cv2.BORDER_REPLICATE),cv2.DIST_L2,5)[1:-1,1:-1]-1.2)/(3.5*w/1280),0,1).astype(np.float32)          # no ripples right beside a house, a mast or the shore: they would pull its edge into the water
sky=cv2.erode((A<.02).astype(np.uint8),np.ones((5,5),np.uint8))>0; 
leaf=np.zeros((h,w),np.float32)                                                           # how far leaves sway: part of 4.5 pixels in a picture 1280 wide
if IX is not None and (IX==9).any():
    am=np.where(IX==9,np.clip(.075*914/np.maximum(Z,1.),0,4.5)/4.5,0).astype(np.float32); am[am<.075]=0; am=cv2.GaussianBlur(cv2.dilate(cv2.medianBlur(am,3),np.ones((9,9),np.uint8)),(0,0),3.*w/1280); so=cv2.morphologyEx(((IX==0)&(A>.5)).astype(np.uint8),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5))); so=cv2.GaussianBlur(cv2.dilate(so,np.ones((7,7),np.uint8)).astype(np.float32),(0,0),2.); am=am*np.clip(1-so*1.15,0,1);      # people, houses and trunks stand still
    leaf=np.where(am>.03,am,0); sky&=leaf==0
k_=w/1280; ins=np.zeros((h,w),np.float32); W=np.zeros((h,w),np.uint8)
if ix_:                                                                                  # only the water itself moves, not the rock beside it; the current goes on past the edge, so that nothing is squeezed there
    W=((np.round(S[ix_[0]][:h*sc,:w*sc]).astype(int).reshape(h,sc,w,sc)==7).mean((1,3))>.3).astype(np.uint8); W=cv2.morphologyEx(W,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8)); _,lb,st_,_=cv2.connectedComponentsWithStats((W==0).astype(np.uint8),connectivity=4); W[st_[lb,4]<10]=1
    M=((cv2.erode(W,np.ones((3,3),np.uint8))>0)&(np.linalg.norm(vel,axis=-1)>3*k_)).astype(np.float32); V_=(vel*M[...,None]).astype(np.float32); X_=V_.copy(); kn=M>0
    for s_ in(1.2,2.5,5.,10.):
        g=cv2.GaussianBlur(M,(0,0),s_*k_); n_=~kn&(g>.01); X_[n_]=(cv2.GaussianBlur(V_,(0,0),s_*k_)/np.maximum(g,1e-4)[...,None])[n_]; kn|=n_
    vel=cv2.GaussianBlur(X_,(0,0),1.2*k_); ins=np.clip((cv2.distanceTransform(W,cv2.DIST_L2,5)-.3)/(4.5*k_),0,1)*(np.linalg.norm(vel,axis=-1)>2*k_)
n=np.linalg.norm(vel,axis=-1,keepdims=True); lim=70.*(w/1280); vel=vel*np.minimum(1,lim/np.maximum(n,1e-6)); vel=np.stack([gaussian_filter(vel[...,c],.8) for c in(0,1)],-1); vel[sky]=0; VM=80.*(w/1280); pad=np.pad(sky.astype(np.uint8),((0,0),(1,1))); free=np.clip((cv2.distanceTransform(pad,cv2.DIST_L2,5)[:,1:-1]-1.5)/(48.*w/1280),0,1)      # clouds slow down towards everything that stands before them
o=np.stack([np.where(sky,255,np.where((leaf>0)&(W==0),205+27*leaf,lake*200)),np.where(sky,127.5+127*free,127.5+127.5*np.clip(vel[...,1]/VM,-1,1)),127.5+127.5*np.clip(vel[...,0]/VM,-1,1),255-127*ins],-1).round().clip(0,255).astype(np.uint8); cv2.imwrite(out,o); print(out,o.shape,'moving part',float((ins>0).mean().round(4)),'lake part',float(lk.mean().round(4)),'sky',float(sky.mean().round(3)),'leaves',float((leaf>0).mean().round(3)))
