"""height map of a piece of the valley with roads: topo.py x0 x1 y0 y1 pixels_per_metre out.jpg [contour]"""
import numpy as np,cv2,sys,glob,os
V='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/valley/'; q=np.load(V+'quick.npz'); X0,Y0,ST=-3584.,-2560.,2.; x0,x1,y0,y1,k=(float(a) for a in sys.argv[1:6]); cs=float(sys.argv[7]) if len(sys.argv)>7 else 2.; s=slice(int((y0-Y0)/ST),int((y1-Y0)/ST)),slice(int((x0-X0)/ST),int((x1-X0)/ST)); H,C,T=q['H'][s],q['C'][s].astype(np.float32)/255,q['T'][s].astype(np.float32); S=(int(H.shape[1]*ST*k),int(H.shape[0]*ST*k)); h=cv2.resize(H,S,interpolation=cv2.INTER_LINEAR); c=cv2.resize(C,S,interpolation=cv2.INTER_NEAREST); t=cv2.resize(T,S,interpolation=cv2.INTER_NEAREST); im=np.clip(c**(1/2.2)*1.15,0,1); im[t>1]*=np.array([.62,.80,.62]); gy,gx=np.gradient(h,1/k); sh=np.clip(.75+.5*(gx*.6-gy*.6)/np.sqrt(1+gx**2+gy**2),.3,1.3); im=np.clip(im*sh[...,None],0,1); lv=np.floor(h/cs); m=(lv!=np.roll(lv,1,0))|(lv!=np.roll(lv,1,1)); im[m]*=.5; l5=np.floor(h/cs/5); m=(l5!=np.roll(l5,1,0))|(l5!=np.roll(l5,1,1)); im[m]=(.1,.1,.9); im=(im*255).astype(np.uint8)[...,::-1].copy()
P=lambda p:np.stack([(p[:,0]-x0)*k,(p[:,1]-y0)*k],-1).astype(np.int32); L=[]
for f in ['/home/user/BlackHoleeee/glacier-line/game/data/rail.line']+sorted(glob.glob('/home/user/BlackHoleeee/glacier-line/game/data/lane_*.line')):
    n=os.path.basename(f)[:-5]; d=open(f,'rb').read(); a=int(np.frombuffer(d,'<u4',1,4)[0]); p=np.frombuffer(d,'<f8',a*3,24).reshape(a,3); L.append((n,p)); cv2.polylines(im,[P(p)],False,(0,0,255) if n=='rail' else (255,255,255) if n[:4]=='road' else (0,160,255) if n[:4]=='path' else (255,0,255),1 if k<1 else 2)
for f in sorted(glob.glob(V+'way_*.npz')):
    n=os.path.basename(f)[4:-4]; q_=np.load(f); p=q_['P']; e=np.r_[0,np.cumsum(np.hypot(*np.diff(p[:,:2],axis=0).T))]; u=np.arange(0,e[-1],1.); p=np.stack([np.interp(u,e,p[:,i]) for i in range(3)],-1); L.append((str(q_['kind'])+n,p)); cv2.polylines(im,[P(p)],False,(255,255,255) if str(q_['kind'])!='path' else (0,160,255),1 if k<1 else 2)
im=im[::-1].copy(); g=20 if k>=4 else 100 if k>=1 else 200
for x in range(int(np.ceil(x0/g))*g,int(x1),g): cv2.putText(im,str(x),(int((x-x0)*k),im.shape[0]-4),0,.4,(0,255,255),1,cv2.LINE_AA); cv2.line(im,(int((x-x0)*k),0),(int((x-x0)*k),im.shape[0]),(90,90,90),1)
for y in range(int(np.ceil(y0/g))*g,int(y1),g): cv2.putText(im,str(y),(2,im.shape[0]-int((y-y0)*k)-2),0,.4,(0,255,255),1,cv2.LINE_AA); cv2.line(im,(0,im.shape[0]-int((y-y0)*k)),(im.shape[1],im.shape[0]-int((y-y0)*k)),(90,90,90),1)
for n,p in L:
    o=-1429 if n=='rail' else 0
    for i in range(0,len(p),20 if k>=4 else 100 if k>=1 else 400):
        a=P(p[i:i+1])[0]
        if 0<a[0]<im.shape[1]-20 and 0<a[1]<im.shape[0]: cv2.putText(im,'%d:%.0f'%(i+o,p[i,2]),(int(a[0])+3,im.shape[0]-int(a[1])),0,.36,(255,255,255),1,cv2.LINE_AA)
cv2.imwrite(sys.argv[6],im,[1,92]); print(im.shape,H.min(),H.max())
