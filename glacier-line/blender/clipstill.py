"""page pictures of a place that has a moving scene: the still is the picture of the scene where the page begins, the finer 4K still keeps its detail wherever both agree, the nearness map comes from the empty scene plus the corridor the train runs through.
args: clip id first-picture [old=out/V4K.jpg z0= still=0 folder=]"""
import sys,os,subprocess; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__))); os.environ.setdefault('OIDN_T','1')
import numpy as np,cv2,json
from cut import CLIPS,MO; from dark import rd,pick; from layout import *; import paths
B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/'; clip,i,S=sys.argv[1],sys.argv[2],int(sys.argv[3]); kv=dict(x.split('=') for x in sys.argv[4:]); P=B+'page/img/'; c=CLIPS[clip]; V=VIEWS[c['view']]; o4=[cv2.IMWRITE_JPEG_PROGRESSIVE,1,cv2.IMWRITE_JPEG_OPTIMIZE,1]; plate=B+c['plate'] if 'plate' in c else MO(c['mo'])+'plate.exr'
if kv.get('still')!='0':
    im=cv2.imread(B+f"out/cut/{kv.get('folder',clip)}/{S:04d}.jpg"); cv2.imwrite(P+i+'.jpg',im,[cv2.IMWRITE_JPEG_QUALITY,88,*o4])
    if 'old' in kv:
        a=cv2.imread(B+kv['old']).astype(np.float32); W,H=3840,2148; a=a if a.shape[1]==W else cv2.resize(a,(W,H),interpolation=cv2.INTER_CUBIC); f=im.astype(np.float32); lo=cv2.resize(a,(1920,1074),interpolation=cv2.INTER_AREA); e=np.abs(cv2.GaussianBlur(lo-f,(0,0),1.2)).max(-1)/255.; g=np.abs(cv2.GaussianBlur(lo-f,(0,0),6.)).max(-1)/255.; w=np.clip(1.6-np.maximum(e/.055,g/.035),0,1); w=cv2.GaussianBlur(cv2.erode(w.astype(np.float32),np.ones((3,3),np.uint8)),(0,0),1.5); w=cv2.resize(w,(W,H),interpolation=cv2.INTER_LINEAR)[...,None]; up=cv2.resize(f,(W,H),interpolation=cv2.INTER_CUBIC); o=up+w*(a-cv2.resize(lo,(W,H),interpolation=cv2.INTER_CUBIC)); cv2.imwrite(P+i+'-4k.jpg',np.clip(o+.5,0,255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,int(kv.get('q',84)),*o4]); print('4K detail kept in',round(float(w.mean()),3),'of the picture',os.path.getsize(P+i+'-4k.jpg')//1024,'KB')
Q=rd(plate); Z=Q[[k for k in Q if k.endswith('Depth.Z') or k.endswith('Depth.V')][0]]; A=np.clip(Q[pick(Q,'Combined.A')],0,1); Z=np.where(A<.03,1e5,Z).astype(np.float32); Z=-cv2.resize(cv2.dilate(-Z,np.ones((2,2),np.uint8)),(1280,716),interpolation=cv2.INTER_NEAREST) if Z.shape[1]!=1280 else Z
z0=float(kv.get('z0',np.percentile(Z,.4))); D=np.clip((z0/np.maximum(Z,z0))**.5,0,1).astype(np.float32)
if 'train' in c:                                                                       # where the train passes the picture moves like the train, whether it is there or not
    q=np.arange(-4.,330.,.25); p,t,n=rail(q); K=np.full((716,1280),1e9,np.float32); cells=[]
    for sd in(-1.42,1.42):
        e=p[:,:2]+n[:,:2]*sd; lo=paths.seen(V,np.c_[e,np.full(len(q),RZ+.1)]); hi=paths.seen(V,np.c_[e,np.full(len(q),RZ+3.95)])
        for k in range(len(q)-1):
            z=lo[2][k:k+2]; g=np.array([lo[0][k:k+2],hi[0][k:k+2]])
            if (z>.5).all() and np.isfinite(g).all(): cells.append((float(z.mean()),np.array([[lo[0][k]*1280,lo[1][k]*716],[lo[0][k+1]*1280,lo[1][k+1]*716],[hi[0][k+1]*1280,hi[1][k+1]*716],[hi[0][k]*1280,hi[1][k]*716]])))
    for z,g in sorted(cells,key=lambda v:-v[0]): cv2.fillConvexPoly(K,np.clip(g,-4000,5000).astype(np.int32),z)
    k=np.where(K<Z,np.clip((z0/np.maximum(K,z0))**.5,0,1),0).astype(np.float32); k=cv2.GaussianBlur(k,(0,0),5.); D=np.maximum(D,k)
D=cv2.dilate(D,np.ones((3,3),np.uint8)); D=cv2.medianBlur(D,3); D=cv2.GaussianBlur(D,(0,0),.9); cv2.imwrite(P+i+'-near.jpg',(np.clip(D,0,1)*255+.5).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,93])
if kv.get('flow','1')!='0': r=subprocess.run([sys.executable,B+'py/flow.py',c['view'],plate,P+i+'-flow.png'],capture_output=True,text=True); print(r.stdout[-300:],r.stderr[-600:])
print(i,'z0',round(z0,2),{k:os.path.getsize(P+i+k)//1024 for k in('.jpg','-near.jpg','-flow.png','-4k.jpg') if os.path.exists(P+i+k)},'KB')
