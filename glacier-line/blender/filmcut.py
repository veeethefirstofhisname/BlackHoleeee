"""puts the film together: empty valley + the part around the train of every frame, moving water and clouds, then the darkroom.
args: tag first last out.mp4 ev haze [fps=25 workers=3 darkroom options]"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import os,subprocess,numpy as np,cv2; from multiprocessing import Pool
from dark import *; from layout import VIEWS,RZ,rail
O=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/out/film/'
a=sys.argv[1:]; kv={k:num(v) for k,v in (x.split('=',1) for x in a if '=' in x)}; a=[x for x in a if '=' not in x]; tag,f0,f1,out,EV,HZ=a[0],int(a[1]),int(a[2]),a[3],float(a[4]),float(a[5]); FPS=int(kv.pop('fps',25)); NW=int(kv.pop('workers',3))
cv2.setNumThreads(1); P=rd(O+f'{tag}_plate.exr'); K=rd(O+f'{tag}_sky.exr'); SKY=np.stack([K[pick(K,f'Combined.{c}')] for c in 'RGB'],-1); CK=[pick(P,f'Combined.{c}') for c in 'RGBA']; H,W=P[CK[0]].shape; PC=np.stack([P[k] for k in CK],-1); yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
fl=cv2.imread(O+f'{tag}_flow.png'); leaf=np.where((fl[...,0]>204)&(fl[...,0]<236),(fl[...,0].astype(np.float32)-205)/27.,0).astype(np.float32); lake=np.where(fl[...,0]>202,0,fl[...,0]/200.).astype(np.float32); VM=80.*(W/1280); vel=np.stack([(fl[...,2].astype(np.float32)-127.5)/127.5*VM,(fl[...,1].astype(np.float32)-127.5)/127.5*VM],-1); sky_=P[CK[3]]<.02; vel[sky_]=0; sp=np.linalg.norm(vel,axis=-1); wet=cv2.GaussianBlur(ss(1.5,5.,sp).astype(np.float32),(0,0),1.)[...,None]
W7=np.round(P[[k for k in P if 'Index' in k][0]])==7; W7=cv2.morphologyEx(W7.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8)); _,lb,st_,_=cv2.connectedComponentsWithStats((W7==0).astype(np.uint8),connectivity=4); W7[st_[lb,4]<14]=1; wet=cv2.GaussianBlur(W7.astype(np.float32),(0,0),.7)[...,None]; DW=np.clip((cv2.distanceTransform(W7,cv2.DIST_L2,5)-.4)/7.,0,1).astype(np.float32)
M_=((cv2.erode(W7,np.ones((3,3),np.uint8))>0)&(sp>5)).astype(np.float32); V_=vel*M_[...,None]; VX=V_.copy(); kn=M_>0                         # the current goes on beyond the edge of the water, so nothing is squeezed there
for s_ in(1.5,3.,6.,12.):
    g=cv2.GaussianBlur(M_,(0,0),s_); n_=~kn&(g>.01); VX[n_]=(cv2.GaussianBlur(V_,(0,0),s_)/np.maximum(g,1e-4)[...,None])[n_]; kn|=n_
VX=cv2.GaussianBlur(VX,(0,0),2.); W_=W7.astype(np.float32); g_=cv2.GaussianBlur(W_,(0,0),8.); LI=np.where(g_>.004,np.maximum(cv2.GaussianBlur(PC[...,:3].mean(-1)*W_,(0,0),8.)/np.maximum(g_,1e-4),1e-3),1.)[...,None].astype(np.float32)      # sun and shade stay where they are
def flow(C,t,T=.9):
    """two overlapping copies carried along by the current, fading in and out in turn; only water is carried, never the rock beside it"""
    R=C/LI; o,n=R*.02,np.full((H,W),.02,np.float32)
    for k in(0,.5):
        q=(t/T+k)%1.; d=VX*(q-.5)*T; mx,my=xx-d[...,0],yy-d[...,1]; g=cv2.remap(DW,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)*(1-abs(2*q-1)); o=o+cv2.remap(R,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)*g[...,None]; n=n+g
    return C*(1-wet)+o/n[...,None]*LI*wet
def ripple(C,t):
    dy=(np.sin(xx*.21+yy*1.7+t*2.1)+np.sin(xx*.083-yy*2.3-t*1.6)+np.sin(xx*.37+yy*.9+t*2.9))*.28; dx=(np.sin(xx*.05+yy*1.1+t*1.3)+np.sin(yy*2.9-t*2.2))*.35; r=cv2.remap(C,xx+dx,yy+dy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); m=np.clip(lake*2.,0,1)[...,None]; return C*(1-m)+r*m
_n=np.random.default_rng(4); PH=cv2.resize(cv2.GaussianBlur(_n.random((24,40)).astype(np.float32),(0,0),.8),(W,H),interpolation=cv2.INTER_CUBIC); PH=(PH-PH.min())/np.ptp(PH)*12.; GU=cv2.resize(cv2.GaussianBlur(_n.random((12,90)).astype(np.float32),(0,0),1.6),(W*4,H),interpolation=cv2.INTER_CUBIC); GU=np.clip((GU-GU.mean())/GU.std()*.35+.55,.12,1.2)
def sway(C,t,calm=None):
    """leaves in a light wind; gusts travel from left to right"""
    s=int(W*2.6-t*W*.16)%(3*W); g=GU[:,s:s+W]*leaf*4.5*(W/1280)*(1 if calm is None else calm); dx=(np.sin(t*1.7+PH+yy*.012)+.45*np.sin(t*3.1+PH*2.1))*.62*g; dy=np.sin(t*2.3+PH*1.4+xx*.010)*.34*g; return cv2.remap(C,xx+dx.astype(np.float32),yy+dy.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
V0=VIEWS['hero']; E_=np.array(V0['eye']); ya_,pi_=np.radians(V0['yaw']),np.radians(V0['pitch']); F_=np.array([np.sin(ya_)*np.cos(pi_),np.cos(ya_)*np.cos(pi_),np.sin(pi_)]); R_=np.array([np.cos(ya_),-np.sin(ya_),0.]); U_=np.cross(R_,F_); FL=W/2/np.tan(np.radians(V0['fov']/2)); SD=np.array([np.sin(np.radians(V0['sun']+180)),np.cos(np.radians(V0['sun']+180))])
def outline(d0):
    """where the vehicles stand in the picture, and where their shadow can fall: two masks"""
    A,B=np.zeros((H,W),np.uint8),np.zeros((H,W),np.uint8)
    def put(m,c,y,x,ys,xs,zs,shift=0.):
        P=np.array([[*(c+y*a+x*b+SD*shift*g),RZ+z] for a in ys for b in xs for z in zs for g in(0.,1.)]); q=P-E_; z=q@F_
        if z.min()<.5: return
        cv2.fillConvexPoly(m,cv2.convexHull(np.round(np.stack([W/2+FL*(q@R_)/z,H/2-FL*(q@U_)/z],-1)).astype(np.int32)),1)
    for i in range(9):
        d,h,L=(d0,3.10,6.75) if i==0 else (d0-15.9-18.9*(i-1),6.5,9.75); lo=max(-L,-3.-d)
        if lo>=L-.3: continue
        a,b=rail(d+h)[0][0],rail(d-h)[0][0]; y=(a-b)/np.linalg.norm(a-b); c=(a+b)/2; x=np.array([y[1],-y[0]]); top=4.05 if i else 4.0
        put(A,c,y,x,(lo-.2,L+.2),(-1.45,1.45),(-.05,top)); put(B,c,y,x,(lo-.5,L+.5),(-1.6,1.6),(-2.6,top),7.)
        if i==0 and lo<1.: put(A,c,y,x,(max(lo,-6.6),1.2),(-.95,.95),(3.6,5.95))
    return A,B
def frame(f):
    t=f/FPS; S=dict(P); fn=O+f'{tag}_{f:04d}.exr'; calm_=None
    if os.path.exists(fn):
        Q=rd(fn); n_=np.load(O+f'{tag}_{f:04d}.npy'); b=n_[1:]; h,w=Q[pick(Q,'Combined.R')].shape; x0=int(round(b[0]*W)); y0=H-int(round(b[1]*H))-h; x0=min(max(x0,0),W-w); y0=min(max(y0,0),H-h); sl=np.s_[y0:y0+h,x0:x0+w]; q=np.stack([Q[pick(Q,f'Combined.{c}')] for c in 'RGBA'],-1); p=PC[sl]
        A,B=outline(float(n_[0])); inside=np.zeros((H,W),np.uint8); inside[sl]=1; A&=inside; dist=cv2.distanceTransform(1-A,cv2.DIST_L2,5) if A.any() else np.full((H,W),1e3,np.float32); calm_=np.clip(dist/36.-.12,0,1).astype(np.float32)
    C=sway(ripple(flow(PC,t),t),t,calm_)
    if calm_ is not None and A.any():
        zq,zp=Q[[z for z in Q if z.split('.')[-2]=='Depth'][0]],P[[z for z in P if z.split('.')[-2]=='Depth'][0]][sl]; nz=((np.minimum(zp,900.)-zq)>np.maximum(.35,.004*zq)).astype(np.uint8); nz=cv2.morphologyEx(nz,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8)); nz=cv2.GaussianBlur(cv2.dilate(nz,np.ones((7,7),np.uint8)).astype(np.float32),(0,0),1.2)
        d_=np.abs(cv2.GaussianBlur(q[...,:3],(0,0),1.)-cv2.GaussianBlur(p[...,:3],(0,0),1.)).max(-1)/(p[...,:3].mean(-1)+.04); d_=cv2.GaussianBlur(cv2.dilate(ss(.16,.38,d_).astype(np.float32),np.ones((3,3),np.uint8)),(0,0),1.)
        T=np.clip(1.-(dist-2.)/3.5,0,1)[sl].astype(np.float32)*np.maximum(nz,d_); T3=T[...,None]          # the train itself, with a narrow soft edge
        e=np.minimum(np.minimum(xx[:h,:w]+(1e3 if x0==0 else 0),w-1-xx[:h,:w]+(1e3 if x0+w>=W else 0)),np.minimum(yy[:h,:w]+(1e3 if y0==0 else 0),h-1-yy[:h,:w]+(1e3 if y0+h>=H else 0))); e=np.clip(e/8,0,1)
        k=(T<.02).astype(np.float32); g=lambda a:cv2.GaussianBlur(a*k[...,None],(0,0),2.2); r=(g(q[...,:3])+2e-4)/(g(p[...,:3])+2e-4); u=np.abs(r-1).max(-1); u=cv2.GaussianBlur(ss(.10,.24,u).astype(np.float32),(0,0),1.5); sb=cv2.GaussianBlur(cv2.dilate(B,np.ones((9,9),np.uint8)).astype(np.float32),(0,0),6.)[sl]
        r=1+(np.clip(r,.08,2.2)-1)*(u*sb*e*np.clip((cv2.GaussianBlur(k,(0,0),2.2)-.08)/.2,0,1))[...,None]; C=C.copy(); c_=C[sl].copy(); c_[...,:3]*=r; C[sl]=c_*(1-T3)+q*T3                          # around it the still valley, darkened where the shadow of the train falls
        for z in list(S):
            if 'Mist' in z or 'Depth' in z or 'Index' in z:
                kq=[y_ for y_ in Q if y_.split('.')[-2:]==z.split('.')[-2:]]
                if kq: v=S[z].copy(); v[sl]=np.where(T>.5,Q[kq[0]],v[sl]); S[z]=v
    for i,k in enumerate(CK): S[k]=C[...,i]
    sk=cv2.warpAffine(SKY,np.float32([[1,0,-1.4*(W/1280)*t],[0,1,0]]),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    X,_=compose(S,sk,EV,HZ,**{k:v for k,v in kv.items() if k not in GK+DK}); Y=develop(X,seed=f,**{**dict(grain=.006),**{k:v for k,v in kv.items() if k in GK+DK}}); cv2.imwrite(O+f'{tag}_{f:04d}.jpg',(Y[...,::-1]*255+.5).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,97]); return f
if __name__=='__main__':
    with Pool(NW) as p:
        for i,f in enumerate(p.imap_unordered(frame,range(f0,f1),chunksize=2)):
            if i%25==0: print('frame',f,flush=True)
    subprocess.run(['ffmpeg','-v','error','-y','-framerate',str(FPS),'-start_number',str(f0),'-i',O+f'{tag}_%04d.jpg','-frames:v',str(f1-f0),'-vf',('scale=1932:1080:flags=lanczos,crop=1920:1080' if W>=1900 else 'scale=1288:720:flags=lanczos,crop=1280:720')+f',fade=t=in:st=0:d=.5,fade=t=out:st={(f1-f0)/FPS-.6:.2f}:d=.6','-c:v','libx264','-preset','slow','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',out],check=True); print('film',out,os.path.getsize(out)//1024,'KB')
