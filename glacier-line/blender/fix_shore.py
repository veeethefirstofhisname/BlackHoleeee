"""village picture: the water by the left beach gets lighter towards the sand, as shallow water does (the bottom there was rendered too dark)"""
import OpenEXR,numpy as np,cv2,os
p=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/out/V4K.exr'; S={}
for q in OpenEXR.File(p,separate_channels=True).parts: S.update({k:np.array(v.pixels) for k,v in q.channels.items()})
key=lambda c:[k for k in S if k.endswith('Combined.'+c)][0]; I=np.round(S[[k for k in S if 'Object Index' in k][0]]); x1,y0,y1=640,820,1130; C=np.stack([S[key(c)][y0:y1,:x1] for c in 'RGB'],-1).astype(np.float32); w=(I[y0:y1,:x1]==8).astype(np.float32); Z=S[[k for k in S if k.endswith('Depth.Z')][0]][y0:y1,:x1].astype(np.float32); w=np.maximum(w,cv2.medianBlur(cv2.dilate(w,np.ones((3,3))),5)*(cv2.blur(w,(9,9))>.12)); w=cv2.medianBlur(w,5)
ys=[]; xs=np.arange(100,360)
for x in xs: k=np.nonzero(w[140:,x]<.5)[0]; ys.append(y0+140+(k[0] if len(k) else 200))
a,b=np.polyfit(xs[np.array(ys)<1125],np.array(ys)[np.array(ys)<1125],1); 
for _ in range(4): r=np.abs(np.array(ys)-(a*xs+b))<9; a,b=np.polyfit(xs[r],np.array(ys)[r],1)
print('shoreline',round(a,3),round(b,1),'fits',int(r.sum()),'of',len(xs)); yy,xx=np.mgrid[y0:y1,0:x1].astype(np.float32); d=(a*xx+b)-yy
own=cv2.GaussianBlur(C*w[...,None],(0,0),8)/np.maximum(cv2.GaussianBlur(w,(0,0),8),1e-3)[...,None]; D0=150.; row=np.clip((a*np.arange(x1)+b-D0-y0).round().astype(int),0,y1-y0-1); base=np.stack([own[np.clip(row+k,0,y1-y0-1),np.arange(x1)] for k in range(-14,15)]).mean(0); base=cv2.GaussianBlur(base[None],(0,0),40)[0] if False else np.stack([np.convolve(np.pad(base[:,i],60,'edge'),np.ones(121)/121,'valid') for i in range(3)],1)
s=lambda t:(lambda t:t*t*(3-2*t))(np.clip(t,0,1)); u=s(d/D0)[...,None]; sand=np.array([.150,.262,.300],np.float32)*(base.mean()/.13)**.3; shal=base[None]*.35+sand*.65; T=base[None]*u+shal*(1-u); g=np.clip(T/np.maximum(own,1e-3),.6,3.2); m=(s((x1-60-xx)/150)*s((D0+30-d)/60)*w)[...,None]; N=C*(1+(g-1)*m); print('gain near the beach',np.round(g[(d<12)&(w>0)&(xx>100)&(xx<360)].mean(0),2))
for i,c in enumerate('RGB'): S[key(c)][y0:y1,:x1]=N[...,i]
OpenEXR.File({'compression':OpenEXR.ZIP_COMPRESSION,'type':OpenEXR.scanlineimage},S).write(p+'.tmp.exr'); os.replace(p+'.tmp.exr',p); print('done')
