"""page pictures of a place that has a moving scene: the still is the picture of the scene where the page begins, the finer 4K still keeps its detail wherever both agree, the nearness map comes from the empty scene plus the corridor the train runs through.
args: clip id first-picture [old=out/V4K.jpg z0= still=0 folder= flat=.5 (nearness of the farthest traffic) soft=20 moved=1 (what moves stays as it is in the scene) or 2 (what moves comes whole and sharp from the 4K still) whole=x0,y0,x1,y1 (only in this part)]"""
import sys,os,subprocess; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__))); os.environ.setdefault('OIDN_T','1')
import numpy as np,cv2,json
from cut import CLIPS,MO; from dark import rd,pick; from layout import *; import paths
B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/'; clip,i,S=sys.argv[1],sys.argv[2],int(sys.argv[3]); kv=dict(x.split('=') for x in sys.argv[4:]); P=B+'page/img/'; c=CLIPS[clip]; V=VIEWS[c['view']]; o4=[cv2.IMWRITE_JPEG_PROGRESSIVE,1,cv2.IMWRITE_JPEG_OPTIMIZE,1]; plate=B+c['plate'] if 'plate' in c else MO(c['mo'])+'plate.exr'
def still_part():
    """1 where nothing moves in this picture, 0 on what drives or walks: a sharp edge from the still must not show through the smear of the open shutter"""
    from cut import Scene; global s; s=Scene(clip); m=np.zeros((s.H,s.W),np.uint8)
    for sl,T,l,z in s.parts(S): m[sl]|=(T<.97)&(z<s.Z[sl])
    m=cv2.dilate(cv2.resize(m,(1920,1074),interpolation=cv2.INTER_NEAREST),np.ones((7,7),np.uint8)).astype(np.float32); print('moves in the still',round(float(m.mean()),3)); return 1-cv2.GaussianBlur(m,(0,0),2.)
def swung(a,lo,f):
    """branches, stalks and people stand a little differently in the scene than in the 4K still: finds for every small part where it has gone, moves the 4K still there and says how well it fits then"""
    y=lambda A:cv2.createCLAHE(3.,(24,14)).apply(cv2.cvtColor(np.clip(A,0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY)); D=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); D.setFinestScale(0); D.setPatchSize(8); D.setPatchStride(3); D.setGradientDescentIterations(40); D.setVariationalRefinementIterations(8); q=D.calc(y(f),y(lo),None); h,w=lo.shape[:2]; far=np.hypot(q[...,0],q[...,1]); H_,W_=a.shape[:2]; k=W_/w
    Q=cv2.resize(q,(W_,H_),interpolation=cv2.INTER_CUBIC)*k; yy,xx=np.mgrid[0:H_,0:W_].astype(np.float32); m=cv2.remap(a,xx+Q[...,0],yy+Q[...,1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); l=cv2.resize(m,(w,h),interpolation=cv2.INTER_AREA); e=np.abs(cv2.GaussianBlur(l-f,(0,0),1.2)).max(-1)/255.; g=np.abs(cv2.GaussianBlur(l-f,(0,0),6.)).max(-1)/255.; u=f.mean(-1)/255.; c_=np.sqrt(np.maximum(cv2.GaussianBlur(u*u,(0,0),2.5)-cv2.GaussianBlur(u,(0,0),2.5)**2,0)); v=np.clip(1.6-np.maximum(e/(.055+.60*c_),g/(.035+.12*c_)),0,1)*np.clip((9.-far)/3.,0,1); v=cv2.GaussianBlur(cv2.erode(v.astype(np.float32),np.ones((3,3),np.uint8)),(0,0),1.5); print('moved along with the wind: fits in',round(float(v.mean()),3)); return m-cv2.resize(l,(W_,H_),interpolation=cv2.INTER_CUBIC),v
if kv.get('still')!='0':
    im=cv2.imread(B+f"out/cut/{kv.get('folder',clip)}/{S:04d}.jpg"); cv2.imwrite(P+i+'.jpg',im,[cv2.IMWRITE_JPEG_QUALITY,88,*o4])
    if 'old' in kv:
        a=cv2.imread(B+kv['old']).astype(np.float32); W,H=3840,2148; a=a if a.shape[1]==W else cv2.resize(a,(W,H),interpolation=cv2.INTER_CUBIC); f=im.astype(np.float32); lo=cv2.resize(a,(1920,1074),interpolation=cv2.INTER_AREA); e=np.abs(cv2.GaussianBlur(lo-f,(0,0),1.2)).max(-1)/255.; g=np.abs(cv2.GaussianBlur(lo-f,(0,0),6.)).max(-1)/255.; w=np.clip(1.6-np.maximum(e/.055,g/.035),0,1); w=cv2.GaussianBlur(cv2.erode(w.astype(np.float32),np.ones((3,3),np.uint8)),(0,0),1.5); sw=swung(a,lo,f) if kv.get('wind','1')=='1' else None; G=still_part() if kv.get('moved') in('1','2') else None; w=w*G if kv.get('moved')=='1' else w; w=cv2.resize(w,(W,H),interpolation=cv2.INTER_LINEAR)[...,None]; up=cv2.resize(f,(W,H),interpolation=cv2.INTER_CUBIC); o=up+w*(a-cv2.resize(lo,(W,H),interpolation=cv2.INTER_CUBIC))
        if sw is not None: d,v=sw; v=v*G if kv.get('moved')=='1' else v; v=cv2.resize(v,(W,H),interpolation=cv2.INTER_LINEAR)[...,None]; o=o*(1-v)+v*(up+d); w=np.maximum(w,v)
        if kv.get('moved')=='2':                                                       # whole from the 4K still, only its light follows the scene; the smaller still is made from it
            G=1-G
            if 'whole' in kv: x0,y0,x1,y1=(float(v) for v in kv['whole'].split(',')); K=np.zeros(G.shape,np.float32); K[int(y0*1074):int(y1*1074),int(x0*1920):int(x1*1920)]=1; G=G*cv2.GaussianBlur(K,(0,0),3.)
            G=cv2.resize(G,(W,H),interpolation=cv2.INTER_LINEAR)[...,None]; o=o*(1-G)+G*(a+cv2.resize(cv2.GaussianBlur(f-lo,(0,0),40.),(W,H),interpolation=cv2.INTER_LINEAR)); im=np.clip(cv2.resize(o,(1920,1074),interpolation=cv2.INTER_AREA)+.5,0,255).astype(np.uint8); cv2.imwrite(P+i+'.jpg',im,[cv2.IMWRITE_JPEG_QUALITY,88,*o4])
        cv2.imwrite(P+i+'-4k.jpg',np.clip(o+.5,0,255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,int(kv.get('q',84)),*o4]); print('4K detail kept in',round(float(w.mean()),3),'of the picture',os.path.getsize(P+i+'-4k.jpg')//1024,'KB')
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
if 'clip' in c:                                                                        # the page knows only how near the empty place is. So that a bus in front of the lake is not bent, everything beyond the traffic moves as one, and along its way the nearness changes softly
    from cut import Scene; s=Scene(clip); m=np.zeros((s.H,s.W),np.uint8); have=sorted(int(q[:4]) for q in os.listdir(s.dir) if len(q)==8 and q.endswith('.npy'))
    for f in have[::4]:
        for sl,T,l,z in s.real(f): m[sl]|=(T<.8)&(z<s.Z[sl])
    e=float(kv.get('flat',.5)); D=e+.5*((D-e)+np.sqrt((D-e)**2+.02**2)); m=cv2.dilate(cv2.resize(m,(1280,716),interpolation=cv2.INTER_AREA),np.ones((13,13),np.uint8)).astype(np.float32); w=cv2.GaussianBlur(m,(0,0),7.); D=(D*(1-w)+cv2.GaussianBlur(D,(0,0),float(kv.get('soft',20.)))*w).astype(np.float32); print('way of the traffic',round(float((m>0).mean()),3),'of the picture, pictures looked at',len(have[::4]))
D=cv2.dilate(D,np.ones((3,3),np.uint8)); D=cv2.medianBlur(D,3); D=cv2.GaussianBlur(D,(0,0),.9); cv2.imwrite(P+i+'-near.jpg',(np.clip(D,0,1)*255+.5).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,93])
if kv.get('flow','1')!='0': r=subprocess.run([sys.executable,B+'py/flow.py',c['view'],plate,P+i+'-flow.png'],capture_output=True,text=True); print(r.stdout[-300:],r.stderr[-600:])
if kv.get('flow','1')!='0':                                                            # what drives or walks in the still must not ripple with the lake or sway with the leaves behind it
    q=cv2.imread(P+i+'-flow.png',cv2.IMREAD_UNCHANGED); h,w=q.shape[:2]
    from cut import Scene
    if not isinstance(globals().get('s'),Scene): s=Scene(clip)
    m=np.zeros((s.H,s.W),np.uint8)
    for sl,T,l,z in s.parts(S): m[sl]|=(T<.8)&(z<s.Z[sl])
    if s.MB: m[s.MB['sl']]|=s.MB['a']>.12
    for d,X0,Y0,_,_,vx,vy,*_ in s.BO or []:
        k=np.abs(d[...,:3]).max(-1)>.08; t=S/25-s.T/2; x0,y0=int(round(X0+vx*t)),int(round(Y0+vy*t)); xa,ya,xb,yb=max(x0,0),max(y0,0),min(x0+k.shape[1],s.W),min(y0+k.shape[0],s.H); m[ya:yb,xa:xb]|=k[ya-y0:yb-y0,xa-x0:xb-x0]
    m=cv2.dilate(m,np.ones((11,11),np.uint8)); m=cv2.resize(m,(w,h),interpolation=cv2.INTER_AREA)>0; q[m]=(0,128,128,255); cv2.imwrite(P+i+'-flow.png',q); print('kept still for what moves',round(float(m.mean()),4))
print(i,'z0',round(z0,2),{k:os.path.getsize(P+i+k)//1024 for k in('.jpg','-near.jpg','-flow.png','-4k.jpg') if os.path.exists(P+i+k)},'KB')
