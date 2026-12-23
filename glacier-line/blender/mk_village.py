"""ground of the lake village: pads under the houses, lanes, quay, beach and shallow water"""
from village import *; import time; t0=time.time(); st=.5
x=np.arange(-470,150.1,st); y=np.arange(2056,2470.1,st); X,Y=np.meshgrid(x,y); P=np.stack([X.ravel(),Y.ravel()],-1); H,d,s_=vground(X,Y); print('ground',round(time.time()-t0,1))
soft=cv2.GaussianBlur(H.astype(np.float32),(0,0),7); lane=np.zeros(X.shape); edge=np.zeros(X.shape); path=np.zeros(X.shape); Z=H.copy(); wob=fbm(X,Y,scale=3.,oct=4,seed=310)
for n,(hw,pts) in LANES.items():
    r=cKDTree(resample(np.c_[pts,np.zeros(len(pts))],.5)[:,:2]).query(P,distance_upper_bound=16)[0].reshape(X.shape); r=np.where(np.isfinite(r),r,99.); k=1-ss(hw+.6,hw+4.5,r); k=k*ss(-2,.5,d); Z=Z*(1-k)+soft*k
    if n=='cam': path=np.maximum(path,1-ss(hw-.25,hw+.25,r+wob*.45))
    else: lane=np.maximum(lane,1-ss(hw-.10,hw+.12,r+wob*.10)); edge=np.maximum(edge,1-ss(hw+.35,hw+1.0,r+wob*.8))
from corner import corner; lane,edge=corner(X,Y,lane,edge,wob)
PADS=[]; nog=np.zeros(X.shape,bool)
for (t,a,b,k_),(px,py,c,s,hw,hd) in zip(VILH+BOATH,pads(VILH+BOATH)):
    if t=='boathouse': PADS.append((t,a,b,.75,np.radians(k_))); continue
    dd=box_dist(X,Y,px,py,c,s,hw,hd); m=dd<9; zi=float(np.median(Z[dd<1.0])); w=1-ss(1.6,7.5,dd); Z=np.where(m,Z*(1-w)+zi*w,Z); nog|=dd<.25; edge=np.maximum(edge,np.where((dd>0)&(dd<2.2),(1-ss(.5,1.3,dd+wob*.8))*.8,0)); PADS.append((t,a,b,zi+.03,np.radians(k_)))
L=shore_line()[3]; q=ss(L[QUAY[0]]-3,L[QUAY[0]],s_)*ss(L[QUAY[1]]+3,L[QUAY[1]],s_); quay=q*ss(.0,.3,d)*(1-ss(6.2,6.8,d+wob*.2)); beach=(1-q)*ss(-30,-6,d)*(1-ss(1.8,4.6,d+wob*2.4)); beach=np.maximum(beach,(d<.2)*1.)
e=np.minimum.reduce([X-x[0],x[-1]-X,Y-y[0],y[-1]-Y]); Z=Z-3.*(1-ss(0,16,e))*(Z>0.5); gy,gx=np.gradient(cv2.GaussianBlur(Z.astype(np.float32),(0,0),2),st); sl=np.hypot(gx,gy); rock=ss(.85,1.3,sl+fbm(X,Y,scale=22,oct=4,seed=86)*.8)*(d>4)*(X<-300)
mead=np.ones(X.shape)*(1-rock)*ss(-352,-330,X); np.savez(G+'vil.npz',v=np.stack([X,Y,Z],-1).astype(np.float32),rock=rock.astype(np.float32),gravel=beach.astype(np.float32),mead=mead.astype(np.float32),wet=(1-ss(.1,.55,Z)).astype(np.float32),path=np.maximum(path,0).astype(np.float32),lane=lane.astype(np.float32),edge=np.clip(edge-lane,0,1).astype(np.float32),quay=quay.astype(np.float32),hole=np.zeros(X.shape,bool),nogrow=(nog|(lane>.3)|(quay>.3)|(d<1.)),pads=np.array([(SIZE_I,a,b,z_,r) for SIZE_I,(t,a,b,z_,r) in enumerate(PADS)]),types=np.array([p[0] for p in PADS])); print('saved',X.shape,round(time.time()-t0,1),'camera ground',Z[int((VC[1]-y[0])/st),int((VC[0]-x[0])/st)])
# plan
im=np.stack([90+Z*3,130+Z*3,80+Z*3],-1).clip(0,255); im[Z<0]=(190,170,60); im[lane>.5]=(150,150,150); im[quay>.5]=(120,170,200); im[path>.5]=(120,180,220); im[(beach>.5)&(Z>0)]=(180,200,210); im[nog]=(50,60,150); im=im[::-1].astype(np.uint8).copy()
for a in(-29,29): cv2.line(im,(int((VC[0]-x[0])/st),int((y[-1]-VC[1])/st)),(int((pol(a,390)[0]-x[0])/st),int((y[-1]-pol(a,390)[1])/st)),(0,0,255),1)
cv2.imwrite(__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/out/vplan.png',im)
