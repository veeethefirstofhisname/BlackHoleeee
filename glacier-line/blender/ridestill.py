"""page pictures of a ride: the still where the scene begins, the finer 4K still matched to it, and how near everything is. What shows through the panes is as near as the land behind them, so it slides past the window frames when you look round.
args: name(coach|window|fly) layers(out/mo/<tag>) page-id z0 [dir=folder in out/cut four=coach4k swap=x0,x1 q=84 out=page/img/ at=picture]"""
import sys,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np,cv2; from dark import rd,pick; from layout import *
B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/'; name,tag,i,z0=sys.argv[1:4]+[float(sys.argv[4])]; kv=dict(x.split('=',1) for x in sys.argv[5:]); S=int(kv.get('at',RIDES[name]['still'])); L=B+f'out/mo/{tag}/'; P=B+kv.get('out','page/img/'); os.makedirs(P,exist_ok=True); o4=[cv2.IMWRITE_JPEG_PROGRESSIVE,1,cv2.IMWRITE_JPEG_OPTIMIZE,1]; W,H=1280,716
im=cv2.imread(B+f"out/cut/{kv.get('dir',name)}/{S:04d}.jpg"); assert im is not None
if 'swap' in kv:                                                                       # columns of the still that come from the 4K picture, where a blurred mast was left out
    x0,x1=map(int,kv['swap'].split(',')); h,w=im.shape[:2]; q=cv2.resize(cv2.imread(B+f"out/cut/{kv['four']}/{S:04d}.jpg"),(w,h),interpolation=cv2.INTER_AREA).astype(np.float32); f=im.astype(np.float32); x=np.arange(w); k=np.clip(np.minimum(x-x0,x1-x)/6.+.5,0,1)[None,:,None].astype(np.float32); print('swap: difference beside the columns',np.round(np.abs(q-f)[:,[x0-8,x1+8]].mean((0,2)),2)); im=np.clip(f*(1-k)+q*k+.5,0,255).astype(np.uint8)
cv2.imwrite(P+i+'.jpg',im,[cv2.IMWRITE_JPEG_QUALITY,88,*o4])
if 'four' in kv:                                                                       # the detail of the 4K picture wherever both agree
    a=cv2.imread(B+f"out/cut/{kv['four']}/{S:04d}.jpg").astype(np.float32); h4,w4=a.shape[:2]; h,w=im.shape[:2]; f=im.astype(np.float32); lo=cv2.resize(a,(w,h),interpolation=cv2.INTER_AREA); d=cv2.GaussianBlur(lo-f,(0,0),1.2); e=np.abs(d).max(-1)/255.; g=np.abs(cv2.GaussianBlur(lo-f,(0,0),6.)).max(-1)/255.; k=np.clip(1.6-np.maximum(e/.055,g/.035),0,1); k=cv2.GaussianBlur(cv2.erode(k.astype(np.float32),np.ones((3,3),np.uint8)),(0,0),1.5); k=cv2.resize(k,(w4,h4),interpolation=cv2.INTER_LINEAR)[...,None]; up=cv2.resize(f,(w4,h4),interpolation=cv2.INTER_CUBIC); o=up+k*(a-cv2.resize(lo,(w4,h4),interpolation=cv2.INTER_CUBIC)); cv2.imwrite(P+i+'-4k.jpg',np.clip(o+.5,0,255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,int(kv.get('q',84)),*o4]); print('4K detail kept in',round(float(k.mean()),3),'of the picture')
def far(p):
    """distance and coverage of one layer at the size of the page's map; the nearest point of every small square wins"""
    Q=rd(p); Z=Q[[k for k in Q if k.endswith('Depth.Z') or k.endswith('Depth.V')][0]].astype(np.float32); A=np.clip(Q[pick(Q,'Combined.A')],0,1).astype(np.float32); T=np.max([Q[pick(Q,f'Combined.{c}')] for c in 'RGB'],0).astype(np.float32); Z=np.where((Z<=0)|(Z>6e4),6e4,Z); return Z,A,T
near=lambda Z:np.clip((z0/np.maximum(Z,z0))**.5,0,1).astype(np.float32)
down=lambda A:cv2.resize(A,(W,H),interpolation=cv2.INTER_AREA)
def top(D): n=max(int(round(D.shape[1]/W)),1); return cv2.resize(cv2.dilate(D,np.ones((n,n),np.uint8)) if n>1 else D,(W,H),interpolation=cv2.INTER_NEAREST)
Zw,Aw,_=far(L+f'w{S:04d}.exr'); Dw=near(np.where(Aw<.03,6e4,Zw))
if os.path.exists(L+f'v{S:04d}.exr'): Zv,Av,_=far(L+f'v{S:04d}.exr'); Dw=np.maximum(Dw,near(np.where(Av<.3,6e4,Zv)))
D=top(Dw)
if os.path.exists(L+f't{S:04d}.exr'):
    Zt,_,T=far(L+f't{S:04d}.exr'); own=(T<.3).astype(np.float32); m=top(own)>.5; Dt=top(near(Zt)*own); hole=m&(Dt<.05); ok=m&~hole; _,l=cv2.distanceTransformWithLabels((~ok).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); ix=np.zeros(l.max()+1,np.int64); ix[l[ok]]=np.flatnonzero(ok); Dt=np.where(hole,Dt.ravel()[ix[l]],Dt); out=(~cv2.dilate(m.astype(np.uint8),np.ones((3,3),np.uint8)).astype(bool)).astype(np.float32); sg=float(kv.get('soft',16.)); D=cv2.GaussianBlur(D*out,(0,0),sg)/np.maximum(cv2.GaussianBlur(out,(0,0),sg),1e-3); D=np.where(m,np.maximum(Dt,D),D).astype(np.float32); print('own coach covers',round(float(m.mean()),3))      # outside everything moves softly, so that masts flying past are not bent
D=cv2.dilate(D,np.ones((3,3),np.uint8)); D=cv2.medianBlur(D.astype(np.float32),3); D=cv2.GaussianBlur(D,(0,0),.9); cv2.imwrite(P+i+'-near.jpg',(np.clip(D,0,1)*255+.5).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,93])
if kv.get('flow','1')!='0':                                                            # clouds, lake and leaves outside live in the still; the coach round the camera stands still, and nothing of it is pulled into the sky beside it
    import OpenEXR,subprocess
    Q=rd(L+f'w{S:04d}.exr'); O={k:np.array(v,np.float32) for k,v in Q.items() if 'Noisy' not in k}; K=lambda e:[k for k in O if e in k][0]; h,w=O[pick(O,'Combined.A')].shape
    def cover(m,z,ix): m=cv2.resize(m.astype(np.uint8),(w,h),interpolation=cv2.INTER_NEAREST)>0; z=cv2.resize(np.minimum(z,6e4).astype(np.float32),(w,h),interpolation=cv2.INTER_NEAREST); O[pick(O,'Combined.A')][m]=1.; O[K('Depth.Z')][m]=z[m]; O[K('Index')][m]=ix
    if os.path.exists(L+f'v{S:04d}.exr'): Zv,Av,_=far(L+f'v{S:04d}.exr'); cover(Av>.1,Zv,5.)
    if os.path.exists(L+f't{S:04d}.exr'): Zt,_,T=far(L+f't{S:04d}.exr'); cover(cv2.dilate((T<.55).astype(np.uint8),np.ones((3,3),np.uint8)),np.minimum(Zt,40.),5.)
    e=L+f'z_flow_{S:04d}.exr'; OpenEXR.File({'compression':OpenEXR.ZIP_COMPRESSION,'type':OpenEXR.scanlineimage},O).write(e); r=subprocess.run([sys.executable,B+'py/flow.py',name,e,P+i+'-flow.png',f'at={S}'],capture_output=True,text=True); os.remove(e); print(r.stdout[-300:],r.stderr[-600:])
print(i,'middle',round(float(D[340:380,620:660].mean()),3),'share by nearness',np.histogram(D,bins=5,range=(0,1))[0]/D.size,{k:os.path.getsize(P+i+k)//1024 for k in('.jpg','-near.jpg','-flow.png','-4k.jpg') if os.path.exists(P+i+k)},'KB')
