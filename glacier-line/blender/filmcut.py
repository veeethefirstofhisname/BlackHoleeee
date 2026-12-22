"""puts the film together: empty valley + the part around the train of every frame, moving water and clouds, then the darkroom.
args: tag first last out.mp4 ev haze [fps=25 workers=3 darkroom options]"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import os,subprocess,numpy as np,cv2; from multiprocessing import Pool
from dark import *
O=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/out/film/'
a=sys.argv[1:]; kv={k:num(v) for k,v in (x.split('=',1) for x in a if '=' in x)}; a=[x for x in a if '=' not in x]; tag,f0,f1,out,EV,HZ=a[0],int(a[1]),int(a[2]),a[3],float(a[4]),float(a[5]); FPS=int(kv.pop('fps',25)); NW=int(kv.pop('workers',3))
cv2.setNumThreads(1); P=rd(O+f'{tag}_plate.exr'); K=rd(O+f'{tag}_sky.exr'); SKY=np.stack([K[pick(K,f'Combined.{c}')] for c in 'RGB'],-1); CK=[pick(P,f'Combined.{c}') for c in 'RGBA']; H,W=P[CK[0]].shape; PC=np.stack([P[k] for k in CK],-1); yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
fl=cv2.imread(O+f'{tag}_flow.png'); leaf=np.where((fl[...,0]>204)&(fl[...,0]<236),(fl[...,0].astype(np.float32)-205)/27.,0).astype(np.float32); lake=np.where(fl[...,0]>202,0,fl[...,0]/200.).astype(np.float32); VM=80.*(W/1280); vel=np.stack([(fl[...,2].astype(np.float32)-127.5)/127.5*VM,(fl[...,1].astype(np.float32)-127.5)/127.5*VM],-1); sky_=P[CK[3]]<.02; vel[sky_]=0; sp=np.linalg.norm(vel,axis=-1); wet=cv2.GaussianBlur(ss(1.5,5.,sp).astype(np.float32),(0,0),1.)[...,None]
def flow(C,t,T=.9):
    """two overlapping copies carried along by the current, fading in and out in turn"""
    o=0
    for k in(0,.5):
        q=(t/T+k)%1.; d=vel*(q-.5)*T; o=o+cv2.remap(C,xx-d[...,0],yy-d[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)*(1-abs(2*q-1))
    return C*(1-wet)+o*wet
def ripple(C,t):
    dy=(np.sin(xx*.21+yy*1.7+t*2.1)+np.sin(xx*.083-yy*2.3-t*1.6)+np.sin(xx*.37+yy*.9+t*2.9))*.28; dx=(np.sin(xx*.05+yy*1.1+t*1.3)+np.sin(yy*2.9-t*2.2))*.35; r=cv2.remap(C,xx+dx,yy+dy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); m=np.clip(lake*2.,0,1)[...,None]; return C*(1-m)+r*m
_n=np.random.default_rng(4); PH=cv2.resize(cv2.GaussianBlur(_n.random((24,40)).astype(np.float32),(0,0),.8),(W,H),interpolation=cv2.INTER_CUBIC); PH=(PH-PH.min())/np.ptp(PH)*12.; GU=cv2.resize(cv2.GaussianBlur(_n.random((12,90)).astype(np.float32),(0,0),1.6),(W*4,H),interpolation=cv2.INTER_CUBIC); GU=np.clip((GU-GU.mean())/GU.std()*.35+.55,.12,1.2)
def sway(C,t):
    """leaves in a light wind; gusts travel from left to right"""
    s=int(W*2.6-t*W*.16)%(3*W); g=GU[:,s:s+W]*leaf*4.5*(W/1280); dx=(np.sin(t*1.7+PH+yy*.012)+.45*np.sin(t*3.1+PH*2.1))*.62*g; dy=np.sin(t*2.3+PH*1.4+xx*.010)*.34*g; return cv2.remap(C,xx+dx.astype(np.float32),yy+dy.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
def frame(f):
    t=f/FPS; S=dict(P); C=sway(ripple(flow(PC,t),t),t); fn=O+f'{tag}_{f:04d}.exr'
    if os.path.exists(fn):
        Q=rd(fn); b=np.load(O+f'{tag}_{f:04d}.npy')[1:]; h,w=Q[pick(Q,'Combined.R')].shape; x0=int(round(b[0]*W)); y0=H-int(round(b[1]*H))-h; x0=min(max(x0,0),W-w); y0=min(max(y0,0),H-h); sl=np.s_[y0:y0+h,x0:x0+w]; q=np.stack([Q[pick(Q,f'Combined.{c}')] for c in 'RGBA'],-1); p=PC[sl]
        d=np.abs(q-p)[...,:3].max(-1)/(p[...,:3].mean(-1)+.04); d=np.maximum(d,np.abs(q[...,3]-p[...,3])*3); m=ss(.12,.34,cv2.GaussianBlur(d.astype(np.float32),(0,0),1.3)).astype(np.float32); m=cv2.GaussianBlur(cv2.dilate(m,np.ones((5,5),np.uint8)),(0,0),1.4)
        e=np.minimum(np.minimum(xx[:h,:w]+(1e3 if x0==0 else 0),w-1-xx[:h,:w]+(1e3 if x0+w>=W else 0)),np.minimum(yy[:h,:w]+(1e3 if y0==0 else 0),h-1-yy[:h,:w]+(1e3 if y0+h>=H else 0))); m*=np.clip(e/8,0,1); m3=m[...,None]; C=C.copy(); C[sl]=C[sl]*(1-m3)+q*m3
        for k in list(S):
            if ('Mist' in k or 'Depth' in k):
                kq=[z for z in Q if z.split('.')[-2:]==k.split('.')[-2:]]
                if kq: v=S[k].copy(); v[sl]=np.where(m>.5,Q[kq[0]],v[sl]); S[k]=v
        ix=[k for k in S if 'Index' in k]
        if ix: v=S[ix[0]].copy(); v[sl]=np.where(m>.5,0,v[sl]); S[ix[0]]=v
    for i,k in enumerate(CK): S[k]=C[...,i]
    sk=cv2.warpAffine(SKY,np.float32([[1,0,-1.4*(W/1280)*t],[0,1,0]]),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    X,_=compose(S,sk,EV,HZ,**{k:v for k,v in kv.items() if k not in GK+DK}); Y=develop(X,seed=f,**{**dict(grain=.006),**{k:v for k,v in kv.items() if k in GK+DK}}); cv2.imwrite(O+f'{tag}_{f:04d}.jpg',(Y[...,::-1]*255+.5).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,97]); return f
if __name__=='__main__':
    with Pool(NW) as p:
        for i,f in enumerate(p.imap_unordered(frame,range(f0,f1),chunksize=2)):
            if i%25==0: print('frame',f,flush=True)
    subprocess.run(['ffmpeg','-v','error','-y','-framerate',str(FPS),'-start_number',str(f0),'-i',O+f'{tag}_%04d.jpg','-frames:v',str(f1-f0),'-vf',('scale=1932:1080:flags=lanczos,crop=1920:1080' if W>=1900 else 'scale=1288:720:flags=lanczos,crop=1280:720')+f',fade=t=in:st=0:d=.5,fade=t=out:st={(f1-f0)/FPS-.6:.2f}:d=.6','-c:v','libx264','-preset','slow','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',out],check=True); print('film',out,os.path.getsize(out)//1024,'KB')
