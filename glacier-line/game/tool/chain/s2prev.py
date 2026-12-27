import numpy as np,cv2
rd=lambda k,b:np.load('s2_%s_%s.npy'%(k,b)).astype(np.float32)
R=np.stack([rd(__import__('sys').argv[1],b) for b in('B04','B03','B02')],-1)/10000.; R=cv2.resize(R,(1800,1800),interpolation=cv2.INTER_AREA)
h=np.load('r20.npy'); print('r20',h.shape,np.nanmin(h),np.nanmax(h))
gx,gy=np.gradient(h,axis=1)/20,np.gradient(h,axis=0)/20; sh=np.clip((-gx*(-.5)+-gy*(.35)+.8)/np.sqrt(1+gx**2+gy**2),0,1.2)
I=np.clip(R*4.2,0,1)**(1/2.2); I=(I[::-1]*255).astype(np.uint8); H=(np.clip(sh[::-1],0,1)*255).astype(np.uint8); H=np.repeat(H[...,None],3,-1)
for A in(I,H): p=lambda x,y:(int((x+18000)/20),int((18000-y)/20)); cv2.rectangle(A,p(-3584,5632),p(3584,-2560),(255,220,0),3)
cv2.imwrite('s2prev.jpg',np.concatenate([I,H],1)[:,:,::-1][::2,::2],[1,88])
B=np.clip(R*4.2,0,1)**(1/2.2)
