"""a moving scene from its parts: still plate, layers of all that moves, shadows, water, boats, clouds, leaves; then the darkroom.
args: clip [first last] [workers=2 only=12,40 out=folder w=1920] -> out/cut/<clip>/NNNN.jpg"""
import sys,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__))); os.environ.setdefault('OIDN_T','1'); os.environ.setdefault('NUMBA_NUM_THREADS','1')
import OpenEXR
import numpy as np,cv2,time; from multiprocessing import Pool
from dark import *; from layout import *; import oidn,blades,spray
cv2.setNumThreads(1); FPS=25.; MO=lambda t:B+f'out/mo/{t}/'
CLIPS=dict(
 bridge=dict(mo='B',plate='out/film/F_plate.exr',sky='out/film/F_sky.exr',flow='out/film/F_flow.png',view='hero',look='default',ev=.66,n=288,train=(-22.,.60),rep=(400,63),wide='out/film/F_sky_wide.exr',stalks=0,fall=('BW',(.765,.425,.945,.80)),lake=('B6',(.32,.23,.705,.395))),
 street=dict(soft=1,resting=[(1708,725,1900,832)],lake=('V1',(.2,.525,.5,.70)),more='V1w,V1x',clip='s1',mo='V1',view='vil_s1',look='village',ev=.66,n=375,stand='STAND1'),
 quay=dict(lakefirst=1,clip='s2',mo='V2',more='V2q',view='vil_s2',look='village',ev=.66,n=375,stand=[dict(box=(1360,712,1393,793),z=32.4)]+[dict(box=q[:4],z=q[4],sit=1,tall=.85,cm=1.8,seed=9+i) for i,q in enumerate(((722,702,752,738,39.4),(664,702,694,739,39.1),(599,697,627,733,40.8),(629,698,658,733,40.5),(587,701,617,738,39.4),(755,693,782,727,42.3)))]),                     # the visitor on the quay and the guests of the cafe
 village=dict(clip='ov',mo='VO',view='vfilm',look='village',ev=.66,n=350,sky='out/V4K_sky.exr',stand='STAND',glint=.8,lake=('VO',(0,.255,1,.575))),
 loco=dict(lake=('L1',(0,.565,.535,.855)),mo='L1',sky='out/L4K_sky.exr',view='loco',look='loco',ev=.72,n=400,train=(28.,.60),rep=(173,63),shape=1,mist=1,soft=.75,blades=16.),
 stream=dict(mo='S1',sky='out/S4K_sky.exr',flow='out/mo/S1/flow.png',view='stream',look='stream',ev=.71,n=540,train=(-21.2,.60),rep=(321,63),shape=1,mist=1,stand=[dict(box=(196,540,350,762),z=11.05,arm=(268,592,345,558),seed=2,cm=2.6),dict(box=(402,693,478,868),z=11.2,seed=5,cm=2.6)]))
CLIPS['bridge_s']=dict(CLIPS['bridge'],mo='B7')                                           # the engine coming close with a short exposure
CLIPS['street_s']=dict(CLIPS['street'],more='V1w,V1x,V1s',own=dict(V1s='coupe_blue,jeep_body'))                              # the two cars close to the camera with a short exposure
CLIPS['quay_s']=dict(CLIPS['quay'],more='V2q,V2s',own=dict(V2s='coupe_silver'))                                    # the silver car on the quay, too
CLIPS['loco_s']=dict(CLIPS['loco'],mo='L2')                                 # the same passing, taken with a short exposure: every letter on the engine stays sharp
for _k in('loco','stream'): CLIPS[_k+'0']=dict(CLIPS[_k],mo=CLIPS[_k]['mo'][0]+'0'); CLIPS[_k+'0'].pop('flow',None); CLIPS[_k+'0'].update(dict(deep=1) if os.environ.get('DEEP') else {})                    # small test versions
xyz=lambda Q,s,ks='RGB':np.stack([Q[pick(Q,f'{s}.{c}')] for c in ks],-1)
cutpx=lambda q,n:int(np.float32(q)*np.float32(n))                                       # the renderer cuts the edge of a region off to whole pixels, it does not round
def smaller(c,Y,X,n,near=False):
    """a piece of a picture that is n times finer, its corner at row Y, column X, brought down to whole pixels: (piece, row, column). near=True: one value per pixel instead of the mean"""
    if n==1: return c,Y,X
    h,w=c.shape[:2]; a,b=Y%n,X%n; o=np.zeros((-(-(a+h)//n)*n,-(-(b+w)//n)*n)+c.shape[2:],np.float32); o[a:a+h,b:b+w]=c
    if near: return o[n//2::n,n//2::n],Y//n,X//n
    return o.reshape((o.shape[0]//n,n,o.shape[1]//n,n)+c.shape[2:]).mean((1,3)),Y//n,X//n
def patch(P,path,box):
    """a region of the still picture that was rendered again, maybe finer than the clip: soft edge for the light, hard edge for depth and kind. Where the region ends with the picture there is no edge"""
    Q=rd(path); x0,y0,x1,y1=box; H,W=P[pick(P,'Combined.R')].shape; h,w=Q[pick(Q,'Combined.R')].shape; n=max(1,int(round(w/((x1-x0)*W)))); X=cutpx(x0,W*n); Y=H*n-cutpx(1-y1,H*n)-h; far=1e6
    yy,xx=np.mgrid[0:h,0:w].astype(np.float32); d=np.minimum(np.minimum(xx if x0>0 else far,w-1-xx if x1<1 else far),np.minimum(yy if y0>0 else far,h-1-yy if y1<1 else far)); e=np.clip((d-2*n)/(14.*n),0,1); e=(e*e*(3-2*e)).astype(np.float32); E,Y_,X_=smaller(e,Y,X,n); sl=np.s_[Y_:Y_+E.shape[0],X_:X_+E.shape[1]]; P={k:v.copy() for k,v in P.items()}
    for k in P:
        q=[v for v in Q if v.split('.')[-2:]==k.split('.')[-2:]]
        if q: a=P[k][sl]; b=Q[q[0]].astype(np.float32); P[k][sl]=np.where(E>.5,smaller(b,Y,X,n,True)[0],a) if any(m in k for m in('Depth','Index')) else a*(1-E)+smaller(b*e,Y,X,n)[0]
    print('region from',path[len(B):],'finer by',n,sl,flush=True); return P
def fit(a,W,H): return a if a.shape[1]==W and a.shape[0]==H else cv2.resize(a,(W,H),interpolation=cv2.INTER_AREA if a.shape[1]>W else cv2.INTER_CUBIC)
def panes(d):
    """window panes: parts one can see through that have no way to the open outside. They have no edge to clean"""
    n,lb,st,_=cv2.connectedComponentsWithStats((d<.982).astype(np.uint8),connectivity=4); out=np.zeros(n,bool); out[np.unique(lb[d<.02])]=True; g=~out&(st[:,cv2.CC_STAT_AREA]>36); g[0]=False; return g[lb]
def slits(a,d):
    """gaps one or two pixels wide between two edges (bonnet and wing, box and rail): the cleaning closes them half and a dark seam is left. Their coverage is averaged along the gap instead, in the direction in which it changes least"""
    if min(a.shape)<16: return d
    M=[]; V=[]
    for q in range(8):
        w=np.pi*q/8; K=np.zeros((9,9),np.float32); cv2.line(K,(int(round(4-4*np.cos(w))),int(round(4-4*np.sin(w)))),(int(round(4+4*np.cos(w))),int(round(4+4*np.sin(w)))),1.,1); K/=K.sum(); m=cv2.filter2D(a,-1,K,borderType=cv2.BORDER_REPLICATE); M.append(m); V.append(cv2.filter2D(a*a,-1,K,borderType=cv2.BORDER_REPLICATE)-m*m)
    V=np.stack(V); i=V.argmin(0)[None]; m=np.take_along_axis(np.stack(M),i,0)[0]; k=np.ones((5,5),np.uint8); side=cv2.morphologyEx(np.where(a>.9,1.,0.).astype(np.float32),cv2.MORPH_CLOSE,k)>.5
    w=np.clip((d-m-.045)/.06,0,1)*(side&(m<.85))*np.clip((.06-V.min(0))/.03,0,1); return (d*(1-w)+m*w).astype(np.float32)
def rim(c,a,d):
    """soft edges of a layer: the light is free of noise, its coverage is not. Where the colour of the thing right beside the edge is known, the coverage follows from the light itself"""
    so=a>.985; m=(d>.004)&(d<.975)&~so&~panes(d)
    if not so.any() or not m.any(): return d
    c=np.maximum(c,0); g=cv2.GaussianBlur(so.astype(np.float32),(0,0),.9); F=cv2.GaussianBlur(c*so[...,None],(0,0),.9)/np.maximum(g,1e-4)[...,None]; D,lb=cv2.distanceTransformWithLabels((~so).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); u=np.zeros(lb.max()+1,np.int64); r=np.flatnonzero(so.ravel()); u[lb.ravel()[r]]=r; F=F.reshape(-1,3)[u[lb.ravel()]].reshape(c.shape)
    sh=cv2.erode(cv2.GaussianBlur(d,(0,0),.7),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))                             # shade on the ground right beside the edge: there the coverage does not fall to zero
    q=np.clip((c*F).sum(-1)/np.maximum((F*F).sum(-1),1e-9),0,1); q=q+(1-q)*sh; b=cv2.GaussianBlur(d,(0,0),.85); w=np.clip(F.max(-1)/.006-.4,0,1)*np.clip(2.-D/6.,0,1)*np.clip(1.9-np.abs(q-b)*6.,0,1); n=np.clip(1.5-D/4.,0,1)*.7*np.clip(1-sh/.25,0,1)
    return np.where(m,(d*(1-n)+b*n)*(1-w)+q*w,d).astype(np.float32)
def standing(s,names):
    """who stands still in this view, seen from the camera: boxes for alive.Stand"""
    import layout; v=np.load(B+'geo/vil.npz')['v']; X0,Y0=v[0,0,:2]; O=[]
    for i,p in enumerate(getattr(layout,names)):
        x,y=p[1:3]; g=v[int((y-Y0)/.5),int((x-X0)/.5),2]; q=np.array([x,y,g])-s.E; z=q@s.F
        if z<4 or s.FL/z*1.75<26*s.W/1920.: continue
        u=s.W/2+s.FL*(q@s.R)/z; b=s.H/2-s.FL*(q@s.U)/z; t=s.H/2-s.FL*((q+[0,0,1.80])@s.U)/z; w=.42*s.FL/z
        if u<0 or u>s.W or b<0 or t>s.H: continue
        Q=s.Z[int(max(t,0)):int(min(b,s.H)),int(max(u-.12*s.FL/z,0)):int(min(u+.12*s.FL/z+1,s.W))]; seen=float(np.mean(np.abs(Q-z)<.6)) if Q.size else 0.
        if seen>.45: k=1920./s.W; O.append(dict(box=((u-w)*k,t*k,(u+w)*k,b*k),z=float(z),tall=1.80,seed=30+i,cm=2.6)); print('standing',p[0],[round(j) for j in O[-1]['box']],round(z,1),'m, seen',round(seen,2))
    return O
class Scene:
    def __init__(s,name):
        s.name=name; s.c=c=CLIPS[name]; s.dir=MO(c['mo']); P=rd(B+c['plate'] if 'plate' in c else s.dir+'plate.exr'); P=patch(P,MO(c['lake'][0])+'plate_lake.exr',c['lake'][1]) if 'lake' in c and os.path.exists(MO(c['lake'][0])+'plate_lake.exr') else P; P=s.dryrock(P); s.P=P; s.CK=[pick(P,f'Combined.{q}') for q in 'RGBA']; s.PC=xyz(P,'Combined','RGBA'); s.H,s.W=H,W=s.PC.shape[:2]; s.zk=[k for k in P if k.endswith('Depth.Z') or k.endswith('Depth.V')][0]; s.mk=[k for k in P if 'Mist' in k][0]; s.Z=P[s.zk]; s.ix=np.round(P[[k for k in P if 'Index' in k][0]]).astype(np.int16); s.cl=np.where(s.ix>=60,s.ix,0); s.ix=np.where(s.ix>=60,0,s.ix).astype(np.int16); P[[k for k in P if 'Index' in k][0]]=s.ix.astype(np.float32); s.k=W/1280.
        sk=B+c['sky'] if 'sky' in c else s.dir+'sky.exr'; s.SKY=fit(xyz(rd(sk),'Combined').astype(np.float32),W,H) if os.path.exists(sk) else None
        s.pad=0
        if os.path.exists(B+s.c.get('wide','-')): s.SKY=xyz(rd(B+s.c['wide']),'Combined').astype(np.float32); s.pad=((s.SKY.shape[1]-W)/2,(s.SKY.shape[0]-H)/2)                     # more sky at the sides for clouds that wander further
        s.kv={k:num(v) for k,v in (x.split('=',1) for x in open(B+'looks/'+c['look']).read().split() if '=' in x)}
        V=VIEWS[c['view']]; s.V=V; s.E=np.array(V['eye'],float); y,p=np.radians(V['yaw']),np.radians(V['pitch']); s.F=np.array([np.sin(y)*np.cos(p),np.cos(y)*np.cos(p),np.sin(p)]); s.R=np.array([np.cos(y),-np.sin(y),0.]); s.U=np.cross(s.R,s.F); s.FL=W/2/np.tan(np.radians(V['fov']/2))
        s.yy,s.xx=np.mgrid[0:H,0:W].astype(np.float32); s.D=(s.F+s.R*((s.xx+.5-W/2)/s.FL)[...,None]+s.U*((H/2-s.yy-.5)/s.FL)[...,None]).astype(np.float32)
        g=np.random.default_rng(4); PH=cv2.resize(cv2.GaussianBlur(g.random((24,40)).astype(np.float32),(0,0),.8),(W,H),interpolation=cv2.INTER_CUBIC); s.PH=(PH-PH.min())/np.ptp(PH)*12.; GU=cv2.resize(cv2.GaussianBlur(g.random((12,90)).astype(np.float32),(0,0),1.6),(W*4,H),interpolation=cv2.INTER_CUBIC); s.GU=np.clip((GU-GU.mean())/GU.std()*.35+.55,.12,1.2)
        s.VY=.012; e=np.clip(np.minimum(np.minimum(s.xx,W-1-s.xx),np.minimum(s.yy,H-1-s.yy))/((60. if s.c.get('soft') else 26.)*s.k),0,1); s.brd=e*e*(3-2*e)                                                              # at the edge of the picture nothing sways: there is nothing beyond it that could come in
        if s.c.get('stalks',1):                                                             # grass and twigs close to the camera bend as a whole, they do not wriggle
            q=cv2.resize(cv2.GaussianBlur(g.random((8,13)).astype(np.float32),(0,0),.9),(W,H),interpolation=cv2.INTER_CUBIC); q=(q-q.min())/np.ptp(q)*4.5+np.mgrid[0:H,0:W][1].astype(np.float32)*.0045; w=cv2.GaussianBlur(np.clip((np.minimum(s.Z,200)-28.)/60.,0,1).astype(np.float32),(0,0),14.); s.PH=q*(1-w)+s.PH*w; s.VY=.002+.010*w
        s.T=c['n']/FPS; s.leaves(); s.stream(); s.lake(); s.boats(); s.empty(); s.stalks(); s.washing()
        from alive import Stand
        s.men=[Stand(s.Z,T=s.T,ix=s.ix,**q) for q in(standing(s,s.c['stand']) if isinstance(s.c.get('stand'),str) else s.c.get('stand',()))]
        if 'train' in c: s.rails()
        s.BL=None
        if c.get('blades'): s.BL=blades.learn(s,float(c['blades']),cutpx)                             # single stalks of grass in front of the train
    # ------------------------------------------------ washing on the line: object numbers from 60 on, one for each piece
    def washing(s):
        s.WL=[]; near=lambda m:(lambda lb:(lambda u,r:(u.__setitem__(lb.ravel()[r],r),u[lb.ravel()])[1])(np.zeros(lb.max()+1,np.int64),np.flatnonzero(m.ravel())))(cv2.distanceTransformWithLabels((~m).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)[1])
        for i in np.unique(s.cl)[1:]:
            m=s.cl==i; n=int(m.sum())
            if n<30: continue
            y,x=np.nonzero(m); z=float(np.median(s.Z[m])); k=s.FL/z; p=int(.10*k+5); y0,y1,x0,x1=max(y.min()-3,0),min(y.max()+p,s.H),max(x.min()-p,0),min(x.max()+p,s.W); sl=np.s_[y0:y1,x0:x1]; q=m[sl]; w=np.clip((s.yy[sl]-y.min())/k,0,1.5)**1.25
            f=(s.Z[sl]<z-.22)&~q; u=q|(f&(cv2.morphologyEx(q.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((9,9),np.uint8))>0)); c=q&(cv2.dilate(f.astype(np.uint8),np.ones((3,3),np.uint8))==0); c=c if c.sum()>20 else q    # a stalk in front of a sheet is no hole in the sheet
            wide=cv2.dilate(u.astype(np.uint8),np.ones((3,3),np.uint8))>0; s.WL.append(dict(z=z,k=k,sl=sl,w=w,a=cv2.GaussianBlur(u.astype(np.float32),(0,0),.55),l=np.where(q.ravel()&~u.ravel()|c.ravel(),np.arange(q.size),near(c)),g=near(~wide) if (~wide).any() else np.arange(q.size),b=wide,f=f,x=(s.xx[sl]-x.mean())/k,ph=.9*(int(i)%7)+.35*x.mean()/k))
        s.WL.sort(key=lambda q:-q['z']); len(s.WL) and print(s.name,'pieces of washing',len(s.WL),[round(q['z'],1) for q in s.WL][:12])
    def dry(s,C,t):
        """the washing at the moment t: it swings on its pegs, and the wind runs through the folds"""
        g=.62+.38*np.sin(t*.55+.8)
        for q in s.WL:
            k,w,ph=q['k'],q['w'],q['ph']; v=q['x']*6.283/.42-2.3*t+ph; dx=k*w*(g*(.034*np.sin(1.35*t+ph)+.013*np.sin(3.1*t+1.7*ph))+.006*np.sin(v)); dy=-k*w*g*(.006+.006*np.sin(1.35*t+ph+1.)); O=C[q['sl']].copy(); h,W_,n=O.shape; F=O.reshape(-1,n)
            L=F[q['l']].reshape(O.shape); L[...,:3]*=(1+.055*g*np.cos(v)*np.minimum(w*1.6,1))[...,None]; yy,xx=np.mgrid[0:h,0:W_].astype(np.float32); mx,my=(xx-dx).astype(np.float32),(yy-dy).astype(np.float32); G=np.where(q['b'][...,None],F[q['g']].reshape(O.shape),O)
            a=cv2.remap(q['a'],mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)[...,None]; C[q['sl']]=np.where(q['f'][...,None],O,np.maximum(cv2.remap(L,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE),0)*a+G*(1-a))
        return C
    # ------------------------------------------------ leaves and grass in a light wind
    def leaves(s):
        k=s.k; am=np.where(s.ix==9,np.clip(.075*914/np.maximum(s.Z,1.),0,4.5)/4.5,0).astype(np.float32); am[am<.06]=0; am=cv2.GaussianBlur(cv2.dilate(cv2.medianBlur(am,3),np.ones((9,9),np.uint8)),(0,0),3.*k); so=cv2.morphologyEx(((s.ix==0)&(s.PC[...,3]>.5)).astype(np.uint8),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5))); so=cv2.GaussianBlur(cv2.dilate(so,np.ones((7,7),np.uint8)).astype(np.float32),(0,0),2.); s.leaf=np.where(s.ix==7,0,am*np.clip(1-so*1.15,0,1)); s.leaf[s.leaf<.03]=0
        if s.c.get('stalks',1):                                                              # near grass: the wind pushes with the same force along a whole stalk, or it would curl beside every patch of bare ground
            g=((s.ix==9)&(s.Z<60)).astype(np.float32); ev=cv2.GaussianBlur(np.where(g>0,np.clip(.075*914/np.maximum(s.Z,1.),0,4.5)/4.5,0).astype(np.float32),(0,0),9.*k)/np.maximum(cv2.GaussianBlur(g,(0,0),9.*k),1e-3)
            f=cv2.GaussianBlur(cv2.dilate(g.astype(np.uint8),np.ones((15,15),np.uint8)).astype(np.float32),(0,0),3.*k); s.leaf=np.where(s.ix==7,0,np.maximum(s.leaf*(1-f),ev*f)).astype(np.float32); s.leaf[s.leaf<.03]=0
        s.green=cv2.GaussianBlur((s.ix==9).astype(np.float32),(0,0),.8)
        lf=(s.ix==9)&(s.leaf>0); s.fs=None; s.lf=None                                           # leaves are a layer of their own: what is behind them never bends, masts and railings in front of them stand still
        if lf.any():
            near=lambda m:(lambda lb:(lambda u,r:(u.__setitem__(lb.ravel()[r],r),u[lb.ravel()])[1])(np.zeros(lb.max()+1,np.int64),np.flatnonzero(m.ravel())))(cv2.distanceTransformWithLabels((~m).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)[1])       # for every pixel the nearest one of m
            j=near(lf); fr=(s.ix!=9)&(s.ix!=7)&(s.leaf>0)&(s.PC[...,3]>.5)&(s.Z<s.Z.ravel()[j].reshape(lf.shape)-np.maximum(.3,.01*s.Z)); lc=(cv2.morphologyEx(lf.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))>0)&~(cv2.erode(fr.astype(np.uint8),np.ones((2,2),np.uint8))>0)
            fr=cv2.dilate(fr.astype(np.uint8),np.ones((3,3),np.uint8)); s.fs=cv2.GaussianBlur(fr.astype(np.float32),(0,0),.6)[...,None]; zone=cv2.dilate((s.leaf>0).astype(np.uint8),np.ones((3,3),np.uint8))>0
            s.lo=np.flatnonzero((~lf&zone).ravel()); s.lj=j[s.lo]; wide=cv2.dilate(lc.astype(np.uint8),np.ones((3,3),np.uint8))>0; thin=s.thin(lf,lc,j) if s.c.get('stalks',1) else None; wide=wide if thin is None else wide|(thin>.04); k=near(~wide) if (~wide).any() else np.arange(lf.size); s.bo=np.flatnonzero((wide&zone).ravel()); s.bj=k[s.bo]; s.lf=cv2.GaussianBlur(lc.astype(np.float32),(0,0),.55); s.lf=s.lf if thin is None else np.maximum(s.lf,thin); s.bs=None if thin is None else np.flatnonzero((wide&s.thinzone).ravel()); print(s.name,'still things in front of leaves',int(fr.sum()))
        if s.c.get('resting'):                                                                  # in front of a window with bright frames a thin stalk cannot be told from the frame it shares its pixels with: there it stands still, and the wind grows again slowly round it
            v=np.ones((s.H,s.W),np.float32); q=s.k/1.5
            for x0,y0,x1,y1 in s.c['resting']: v[int(y0*q):int(y1*q),int(x0*q):int(x1*q)]=0
            s.leaf=np.where(v>0,s.leaf*s.slow(v),0).astype(np.float32); s.leaf[s.leaf<.03]=0
    def thin(s,lf,lc,j):
        """stalks thinner than a pixel in front of wood, stone or road: the object number of a pixel only says what is in its middle, so a stalk would fall apart into dots when it moves. Its share of a pixel comes from the colour, and what is behind it is filled in from the pixels left and right of it"""
        ds=cv2.distanceTransform(1-lc.astype(np.uint8),cv2.DIST_L2,5); far=cv2.blur(((s.ix==0)&(s.PC[...,3]>.5)&(s.Z<80)).astype(np.float32),(9,9)); zone=(far>.35)&(s.Z<80)&(ds<2.6)
        free=~((ds<2.6)&(cv2.dilate(zone.astype(np.uint8),np.ones((7,7),np.uint8))>0)); q=np.log1p(np.maximum(s.PC[...,:3],0)*20).astype(np.float32)
        X=np.arange(s.W)[None]; Y=np.arange(s.H)[:,None]; l=np.maximum.accumulate(np.where(free,X,-1),1); r=np.minimum.accumulate(np.where(free,X,10**6)[:,::-1],1)[:,::-1]; l=np.where(l<0,np.where(r<10**6,r,0),l); r=np.where(r>=s.W,l,r); gap=r-l
        w=np.clip((X-l)/np.maximum(gap,1),0,1).astype(np.float32)[...,None]; f=q[Y,l]*(1-w)+q[Y,r]*w; s.behind=(np.expm1(f)/20).astype(np.float32); s.thinzone=zone&(gap<11)
        d=q.reshape(-1,3)[j].reshape(q.shape)-f; n=(d*d).sum(-1); a=np.clip(((q-f)*d).sum(-1)/np.maximum(n,1e-3),0,1)*np.clip(n/.05-.4,0,1); a=np.where(s.thinzone,np.clip(a*1.15-.08,0,1),0).astype(np.float32)
        m=cv2.GaussianBlur(((ds<2.6)&(gap>=11)&(far>.12)&(far<.9)&(s.Z<80)).astype(np.float32),(0,0),4.*s.k); v=np.clip(1.25-cv2.GaussianBlur(np.clip(m*3.,0,1),(0,0),9.*s.k)*1.9,0,1); v=s.slow(v) if s.c.get('soft') else v; s.leaf=(s.leaf*v).astype(np.float32)          # where grass is dense in front of a bench nobody knows what is behind it: there it hardly moves
        return a
    def slow(s,A,up=.021,side=.05):
        """lets a strength between 0 and 1 rise by no more than 'up' in a pixel (of 1920) along the height, so that a stalk leans over as a whole and does not curl where the wind dies down; sideways, from stalk to stalk, it may change faster"""
        u,v=up*1.5/s.k,side*1.5/s.k; A=A.astype(np.float32); still=A<=0
        for _ in range(int(1/u)+2): A=np.minimum(A,np.minimum(cv2.erode(A,np.ones((3,1),np.uint8))+u,cv2.erode(A,np.ones((1,3),np.uint8))+v))
        return np.where(still,0,np.clip((cv2.GaussianBlur(A,(0,0),4.*s.k)-.05)/.95,0,1)).astype(np.float32)                                     # what stood still before stays the untouched picture
    def quiet(s,L,near,f):
        """close to what drives or walks the leaves keep still. A single gap between stalks through which a car is seen must not count, it comes and goes from picture to picture: what counts is where a good part of the ground is covered"""
        if not near.any(): return None
        far=(lambda m:np.clip(cv2.distanceTransform(1-m,cv2.DIST_L2,5)/(56.*s.k)-.05,0,1).astype(np.float32)) if s.c.get('soft') else lambda m:np.clip(cv2.distanceTransform(1-m,cv2.DIST_L2,5)/(24.*s.k)-.12,0,1).astype(np.float32); t=f-1000 if f>=900 else f; w=1.
        if s.name=='village': w=float(np.clip((t+75)/10.,0,1)*np.clip((-23-t)/10.,0,1)); w=w*w*(3-2*w)                          # only where the bus drives behind the grass, the other pictures were finished before
        c=far(near) if w<1 else 0.
        if w>0:
            A=np.zeros((s.H,s.W),np.float32)
            for sl,T,_,z in L: A[sl]=np.maximum(A[sl],1-T)
            c=c*(1-w)+far((cv2.GaussianBlur(A,(0,0),5.*s.k)>.02).astype(np.uint8))*w
        return c
    def gust(s,t):
        """how strong the wind is over the picture: a strip of gusts that drifts by. Where the reading place starts over at the other end of the strip, the old and the new place are blended for two seconds, so that no leaf jumps; beyond its ends the strip is read backwards"""
        W=s.W; r=int(W*2.6-t*W*.16); o=r%(3*W)
        if 0<=r<3*W: return s.GU[:,o:o+W]
        x=np.abs(np.arange(W)+r); x=np.where(x>=4*W,8*W-2-x,x); A=s.GU[:,x]
        if r>=3*W: return A
        a=min(-r/(.32*W),1.); a=a*a*(3-2*a); return A*(1-a)+s.GU[:,o:o+W]*a
    def sway(s,C,t,calm=None,M=None):
        """M: the mist layer. It has to move along with the leaves, or a twig that swings out in front of the open sky gets the haze of the sky behind it"""
        W=s.W; g=s.gust(t)*s.leaf*4.5*s.k*(1 if calm is None else calm)*s.brd; dx=(np.sin(t*1.7+s.PH+s.yy*s.VY)+.45*np.sin(t*3.1+s.PH*2.1))*.62*g; dy=np.sin(t*2.3+s.PH*1.4+s.xx*.010)*.34*g; mx,my=s.xx+dx.astype(np.float32),s.yy+dy.astype(np.float32)
        if s.lf is None: return C if M is None else (C,M)
        n=C.shape[-1]; L=C.copy(); F=L.reshape(-1,n); F[s.lo]=F[s.lj]; G=C.copy(); Q=G.reshape(-1,n); Q[s.bo]=C.reshape(-1,n)[s.bj]
        if s.bs is not None: Q[s.bs,:3]=s.behind.reshape(-1,3)[s.bs]
        a=cv2.remap(s.lf,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)[...,None]; W_=cv2.remap(L,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)*a+G*(1-a)
        z=(s.leaf>0)[...,None]; O=np.where(z,W_*(1-s.fs)+C*s.fs,C)
        if M is None: return O
        q=M.ravel(); l=M.copy(); g=M.copy(); l.ravel()[s.lo]=q[s.lj]; g.ravel()[s.bo]=q[s.bj]; w=np.clip(cv2.remap(l,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE),0,1)*a[...,0]+g*(1-a[...,0]); f=s.fs[...,0]
        return O,np.where(z[...,0],w*(1-f)+M*f,M).astype(np.float32)
    def stalks(s):
        """grass and twigs in front of the things that move. A stalk is thinner than a pixel and shares it with the ground behind: when a car stands behind it, the light of the ground has to go and only the stalk stays"""
        s.gm=None; g=(s.ix==9)&(s.Z<60)
        if 'train' in s.c or not g.any(): return
        P=s.PC[...,:3]; w=(cv2.dilate(g.astype(np.uint8),np.ones((3,3),np.uint8))==0).astype(np.float32); G=P.copy(); k=w>0
        for q in(2.,4.,8.,16.,32.): m=cv2.GaussianBlur(w,(0,0),q); n=~k&(m>.06); G[n]=(cv2.GaussianBlur(P*w[...,None],(0,0),q)/np.maximum(m,1e-3)[...,None])[n]; k|=n
        s.Gr=G.astype(np.float32); s.gm=cv2.dilate(g.astype(np.uint8),np.ones((3,3),np.uint8))>0; s.gz=cv2.erode(np.where(g,s.Z,1e9).astype(np.float32),np.ones((3,3),np.uint8)); s.Sm=cv2.GaussianBlur(cv2.dilate(np.where(g[...,None],P,0).astype(np.float32),np.ones((9,9),np.uint8)),(0,0),3.)*1.2
    def front(s,T,z,sl):
        """how surely the grass stands in front of what moves there, 0 to 1. At a blurred rim or behind a stalk the distance of a single pixel may be the one of the grass itself: what counts is the distance of the places round it that are surely covered"""
        w=(np.clip((.45-T)/.3,0,1)*(z<1e4)).astype(np.float32); zz=np.where(w>0,z,0).astype(np.float32)*w; Zm=np.zeros(T.shape,np.float32); k=np.zeros(T.shape,bool)
        for q in(3.,7.,16.,36.): g=cv2.GaussianBlur(w,(0,0),q*s.k); n=~k&(g>.05); Zm[n]=(cv2.GaussianBlur(zz,(0,0),q*s.k)[n]/g[n]); k|=n
        return np.where(k,np.clip((Zm*.99-s.gz[sl])/(.02*Zm+.05),0,1),0).astype(np.float32)
    def through(s,q,T,c,z,sl):
        """what of the still picture is seen where the moving thing lets a share T through"""
        O=q*T[...,None]
        if s.gm is None: return O
        m=s.gm[sl]&(T<.995)
        if not m.any(): return O
        m=s.front(T,z,sl)*m
        b=np.clip(cv2.GaussianBlur((c.max(-1)>1e-4).astype(np.float32),(0,0),2.)*2-.6,0,1)*m; return O*(1-b[...,None])+np.clip(q-(1-T[...,None])*s.Gr[sl],0,T[...,None]*s.Sm[sl])*b[...,None]
    # ------------------------------------------------ running water, carried along by its current
    def dryrock(s,P):
        """the place behind the waterfall without its water (motion.py ... plate= part= post=nofall.py, may be finer than the clip)"""
        s.FA=None; D=MO(s.c['fall'][0]) if 'fall' in s.c else ''
        if not D or not os.path.exists(D+'plate_part.exr'): return P
        s.FA={}; s.FD=D; return patch(P,D+'plate_part.exr',s.c['fall'][1])
    def fallen(s,C,f):
        """the falling water, a loop of 72 pictures, laid over the rock"""
        k=int((f-1000 if f>=900 else f)%72)
        if k not in s.FA:
            Q=rd(s.FD+f'{k:04d}.exr'); b=np.load(s.FD+f'{k:04d}.npy'); q=np.concatenate([np.maximum(xyz(Q,'Combined'),0),np.clip(Q[pick(Q,'Combined.A')],0,1)[...,None]],-1).astype(np.float32); h,w=q.shape[:2]; n=max(1,int(round(w/((b[2]-b[0])*s.W)))); q,y0,x0=smaller(q,max(s.H*n-cutpx(b[1],s.H*n)-h,0),max(cutpx(b[0],s.W*n),0),n); q=q[:s.H-y0,:s.W-x0]; s.FA[k]=(np.s_[y0:y0+q.shape[0],x0:x0+q.shape[1]],q[...,3:],q[...,:3])
        sl,a,c=s.FA[k]; q=C[sl]; q[...,:3]=q[...,:3]*(1-a)+c; return C
    def mist(s,C,t):
        """fine spray where the fall lands on rock"""
        if not hasattr(s,'SP'): q=s.W/1920.; b=[int(v*q) for v in spray.BOX]; s.SP=(b,spray.veil(s.Z[b[1]:b[3],b[0]:b[2]],b[0],b[1],q))
        b,w=s.SP; a,c=spray.cloud(t,b[0],b[1],b[2]-b[0],b[3]-b[1],s.W/1920.); q=C[b[1]:b[3],b[0]:b[2]]; q[...,:3]=q[...,:3]*(1-(a*w)[...,None])+c*w[...,None]; return C
    def stream(s):
        s.VX=None; p=B+s.c.get('flow','-')
        if not os.path.exists(p): return
        fl=cv2.imread(p); H,W=s.H,s.W; VM=80.*s.k; vel=np.stack([(fl[...,2].astype(np.float32)-127.5)/127.5*VM,(fl[...,1].astype(np.float32)-127.5)/127.5*VM],-1); vel[s.PC[...,3]<.02]=0; sp=np.linalg.norm(vel,axis=-1); W7=cv2.morphologyEx((s.ix==7).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8)); _,lb,st,_=cv2.connectedComponentsWithStats((W7==0).astype(np.uint8),connectivity=4); W7[st[lb,4]<14]=1; s.wet=cv2.GaussianBlur(W7.astype(np.float32),(0,0),.7)[...,None]; s.DW=np.clip((cv2.distanceTransform(W7,cv2.DIST_L2,5)-.4)/7.,0,1).astype(np.float32)
        M=((cv2.erode(W7,np.ones((3,3),np.uint8))>0)&(sp>5)).astype(np.float32); V=vel*M[...,None]; X=V.copy(); kn=M>0
        for q in(1.5,3.,6.,12.): g=cv2.GaussianBlur(M,(0,0),q); n=~kn&(g>.01); X[n]=(cv2.GaussianBlur(V,(0,0),q)/np.maximum(g,1e-4)[...,None])[n]; kn|=n
        s.VX=cv2.GaussianBlur(X,(0,0),2.); w=W7.astype(np.float32); g=cv2.GaussianBlur(w,(0,0),8.); s.LI=np.where(g>.004,np.maximum(cv2.GaussianBlur(s.PC[...,:3].mean(-1)*w,(0,0),8.)/np.maximum(g,1e-4),1e-3),1.)[...,None].astype(np.float32)
    def flow(s,C,t,T=.9):
        """two copies of the water run with the current and take turns; close to a shore a copy counts little. Only the colour moves: how much of a pixel is water never changes, or the sky would shine through it"""
        if s.VX is None: return C
        R=C[...,:3]/s.LI; o,n=R*.02,np.full((s.H,s.W),.02,np.float32)
        for k in(0,.5): q=(t/T+k)%1.; d=s.VX*(q-.5)*T; mx,my=s.xx-d[...,0],s.yy-d[...,1]; g=cv2.remap(s.DW,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)*(1-abs(2*q-1)); o=o+cv2.remap(R,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)*g[...,None]; n=n+g
        O=C.copy(); O[...,:3]=C[...,:3]*(1-s.wet)+o/n[...,None]*s.LI*s.wet; return O
    # ------------------------------------------------ the lake: small waves run with the wind, in true size
    def lake(s):
        L=(s.ix==8)&(s.D[...,2]<-1e-5); s.lk=None
        if L.mean()<.002: return
        Zw=np.where(L,-s.E[2]/np.minimum(s.D[...,2],-1e-5),1e6).astype(np.float32); L&=np.abs(Zw-s.Z)<np.maximum(2.,.06*Zw)+1e4*(s.Z>5e4); s.Zw=np.where(L,Zw,1e6); X=s.E[:2]+s.D[...,:2]*np.minimum(s.Zw,3e4)[...,None]; m=L.astype(np.uint8); s.edge=np.clip((cv2.distanceTransform(m,cv2.DIST_L2,5)-.5)/6.,0,1).astype(np.float32)
        s.WV=[]; vert=s.FL*s.E[2]/np.maximum(s.Zw,1)**2; g=np.random.default_rng(8)                      # pixels per metre away from the camera
        for lam,a in((.9,.5),(1.7,-.35),(3.1,.2),(5.6,-.15),(10.,.3),(19.,-.1)):
            an=-2.2+a; kx,ky=np.sin(an)*2*np.pi/lam,np.cos(an)*2*np.pi/lam; seen=np.clip((lam*vert-2.2)/3.,0,1)*np.clip(1.6-lam*vert/60.,0,1); s.WV.append(((X[...,0]*kx+X[...,1]*ky+g.uniform(0,6.28)).astype(np.float32),1.25*np.sqrt(lam)*2*np.pi/lam,(seen*np.clip(lam*vert*.10,.25,2.6)).astype(np.float32)))
        s.GL=[]                                                                                         # far away single waves are finer than a pixel: there the water shimmers
        for i in range(2): n=np.tile(np.random.default_rng(21+i).normal(size=(512,1024)).astype(np.float32),(2,2)); n=cv2.GaussianBlur(n,(0,0),sigmaX=(2.3,3.3)[i] if s.c.get('lakefirst') else (1.25,2.1)[i],sigmaY=.62 if s.c.get('lakefirst') else .5)[256:768,512:1536]; s.GL.append(np.roll(n/n.std(),(256,512),(0,1)))
        s.gv=np.maximum(2.6*s.FL/np.maximum(s.Zw,60),4.*s.k/1.5).astype(np.float32); s.ga=(np.clip((s.Zw-60)/500,0,1)*(np.clip(1.35-s.Zw/11000,.5,1)*.11 if s.c.get('lakefirst') else .016+.034*np.exp(-s.Zw/900.))*s.edge*m).astype(np.float32); yy,xx=np.nonzero(s.ga>1e-3); s.gb=np.s_[yy.min():yy.max()+1,xx.min():xx.max()+1] if len(yy) else None
        s.lv=np.clip(.55*s.FL/np.maximum(s.Zw,30),.5,14.).astype(np.float32)                            # drift of the fine pattern in pixels per second
        w=m.astype(np.float32); sg=9.*s.k; g_=cv2.GaussianBlur(w,(0,0),sg); s.LB=np.where(g_[...,None]>.004,cv2.GaussianBlur(s.PC[...,:3]*w[...,None],(0,0),sg)/np.maximum(g_,1e-4)[...,None],1.).astype(np.float32); s.lk=w; s.soft=cv2.GaussianBlur(w,(0,0),.7)
    def glint(s,C,t):
        """clouds and snow mirrored in the lake far out: the ripples tear their edges into short streaks that never stand still. Works on the empty lake, before the boats"""
        k=s.c.get('glint',0)
        if not k or s.lk is None or s.gb is None: return C
        b=s.gb
        if not hasattr(s,'GN'):
            s.GN=[]
            for i,(sx,sy) in enumerate(((6.,.75),(15.,1.5))): n=np.tile(np.random.default_rng(51+i).normal(size=(512,1024)).astype(np.float32),(2,2)); n=cv2.GaussianBlur(n,(0,0),sigmaX=sx,sigmaY=sy)[256:768,512:1536]; s.GN.append(np.roll(n/n.std(),(256,512),(0,1)))
            d=cv2.distanceTransform(s.lk.astype(np.uint8),cv2.DIST_L2,5)[b]; s.gd=np.clip((d-3.)/1.5,0,60).astype(np.float32); far=np.clip((s.Zw[b]-110)/260,0,1)*np.clip(d/(22.*s.k),0,1); s.gm_=(k*s.k*far*np.clip(1.25-s.Zw[b]/9000,.35,1)).astype(np.float32)
        q=0
        for i,(sg,vy,w) in enumerate(((1.,.30,1.),(-.7,-.22,.6))): q=q+cv2.remap(s.GN[i],s.xx[b]+sg*t*s.gv[b],s.yy[b]+vy*t*s.gv[b]*.3,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)*w
        q=np.clip(q*s.gm_,-s.gd,s.gd); w,h=q.shape[1],q.shape[0]; x0,y0=b[1].start,b[0].start; C[b]=cv2.remap(C[...,:3] if C.shape[-1]==3 else C[...,:4],s.xx[b]+q*.8,s.yy[b]+q,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE) if C.shape[-1]<=4 else np.dstack([cv2.remap(C[...,i:i+4],s.xx[b]+q*.8,s.yy[b]+q,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).reshape(h,w,-1) for i in range(0,C.shape[-1],4)])
        return C
    def waves(s,C,t,T=2.4):
        if s.lk is None: return C
        dy=np.zeros((s.H,s.W),np.float32)
        for ph,om,am in s.WV: dy+=np.sin(ph-om*t)*am
        dy*=s.edge; dx=dy*.35; A=(C-s.LB)*s.lk[...,None]; o=0
        for k in(0,.5): q=(t/T+k)%1.; w=np.sin(np.pi*q); d=s.lv*(q-.5)*T*s.edge; o=o+cv2.remap(A,s.xx-d+dx,s.yy+dy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)*w
        m=(s.soft*s.edge)[...,None]; C=C*(1-m)+(s.LB+o)*m
        if s.gb is not None:
            b=s.gb; gust=cv2.remap(s.GL[1],s.xx[b]*.035-t*.05,s.yy[b]*.10+t*.02,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP); a=0
            for i,(sg,vy) in enumerate(((1.,.35),(-.8,-.25))): a=a+cv2.remap(s.GL[i],s.xx[b]+sg*t*s.gv[b],s.yy[b]+vy*t*s.gv[b]*.25,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)*.7
            a=(a+.30*np.maximum(a,0)**2-.15)*s.ga[b]*np.clip(1+.55*gust,.25,2.2); C[b]=C[b]*np.clip(1+a,.8,1.5)[...,None]
        return C
    # ------------------------------------------------ boats: the picture with them minus the picture without, moved along
    def boats(s):
        s.BO=[]; s.MB=None; p=s.dir+'plate_part.exr'
        if not os.path.exists(p): return
        bx=[float(v) for v in open(s.dir+'boats.txt').read().split(',')]; Q=xyz(rd(p),'Combined','RGBA'); h,w=Q.shape[:2]; x0=min(cutpx(bx[0],s.W),s.W-w); y0=min(s.H-cutpx(1-bx[1],s.H),s.H-h); D=np.zeros_like(s.PC); D[y0:y0+h,x0:x0+w]=Q-s.PC[y0:y0+h,x0:x0+w]
        import json; mo=json.load(open(s.dir+'boats.json')) if os.path.exists(s.dir+'boats.json') else BOATS
        for x,y,a,v,b in mo:
            q=np.array([x,y,0.])-s.E; z=q@s.F
            if z<5: continue
            u0,v0=s.W/2+s.FL*(q@s.R)/z,s.H/2-s.FL*(q@s.U)/z; hw,up,dn=8.5*s.FL/z,14.5*s.FL/z,max(9.*s.FL/z,6)
            if u0<-hw or u0>s.W+hw: continue
            q1=q+np.array([-np.sin(a),np.cos(a),0.])*v; z1=q1@s.F; vx,vy=(s.W/2+s.FL*(q1@s.R)/z1-u0),(s.H/2-s.FL*(q1@s.U)/z1-v0); X0,X1,Y0,Y1=int(max(u0-hw,0)),int(min(u0+hw,s.W)),int(max(v0-up,0)),int(min(v0+dn,s.H)); d=D[Y0:Y1,X0:X1].copy(); m=np.abs(d[...,:3]).max(-1)/(s.PC[Y0:Y1,X0:X1,:3].mean(-1)+.05); k=cv2.GaussianBlur(cv2.dilate((cv2.GaussianBlur(m.astype(np.float32),(0,0),.8)>.12).astype(np.uint8),np.ones((3,3),np.uint8)).astype(np.float32),(0,0),.8)
            if k.sum()<4: continue
            s.BO.append((d*k[...,None],X0,Y0,u0-X0,v0-Y0,vx,vy,b,z,z*.004+.6))
        s.moored(Q,x0,y0)
        print(s.name,'boats',len(s.BO),[(round(b[1]),round(b[2]),round(b[5],1)) for b in s.BO])
    def moored(s,Q,x0,y0):
        """the sail boat at the jetty: it is close, so it gets a real outline and rocks on its waterline; its mirror image stays in the water and moves with the waves"""
        s.MB=None; m=np.load(B+'geo/moor.npz'); u=(m['tip']-m['root'])[:2]; u=u/np.linalg.norm(u); p=m['root'][:2]+u*22+np.array([-u[1],u[0]])*7.6; q=np.array([*p,0.])-s.E; z=q@s.F
        if z<5: return
        u0,v0=s.W/2+s.FL*(q@s.R)/z,s.H/2-s.FL*(q@s.U)/z; k=s.FL/z; h,w=Q.shape[:2]; X0,X1,Y0,Y1=int(max(u0-9*k,x0)),int(min(u0+9*k,x0+w)),int(max(v0-15.5*k,y0)),int(min(v0+7*k,y0+h))
        if X1-X0<20 or Y1-Y0<20: return
        P=rd(s.dir+'plate_part.exr'); zq=P[[n for n in P if n.endswith('Depth.Z') or n.endswith('Depth.V')][0]]; r=np.s_[Y0-y0:Y1-y0,X0-x0:X1-x0]; sl=np.s_[Y0:Y1,X0:X1]; N=Q[r]; O=s.PC[sl]; Zn,Zo=zq[r],s.Z[sl]; on=((Zn<Zo-.4)&(np.abs(Zn-z)<9)).astype(np.uint8)
        if on.sum()<60: return
        near=cv2.dilate(on,np.ones((5,5),np.uint8))>0; D=np.abs(N[...,:3]-O[...,:3]).max(-1)*near; top=cv2.dilate(D,np.ones((5,5),np.uint8)); inn=cv2.erode(cv2.morphologyEx(on,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8)),np.ones((3,3),np.uint8))>0; a=np.where(inn,1.,np.where(near,np.clip(D/np.maximum(top*.92,.02),0,1),0)).astype(np.float32); a=np.where(inn,1,np.maximum(a-.06,0)/.94)
        wet=((s.ix[sl]==8)&~near).astype(np.float32); R_=cv2.GaussianBlur((N[...,:3].mean(-1)+.004)/(O[...,:3].mean(-1)+.004),(0,0),1.1); g=np.clip((np.abs(np.log(np.clip(R_,.1,6)))-.05)/.12,0,1)*wet; yy=np.arange(Y0,Y1)[:,None]; g*=np.clip((yy-(v0-2.2*k))/(1.2*k),0,1)*np.clip((Y1-yy)/12.,0,1); xx=np.arange(X0,X1)[None]; g*=np.clip((xx-X0)/12.,0,1)*np.clip((X1-xx)/12.,0,1); g=cv2.GaussianBlur(g.astype(np.float32),(0,0),1.2)
        s.MB=dict(sl=sl,o=(X0,Y0),c=(N*a[...,None]).astype(np.float32),a=a.astype(np.float32),r=np.clip((N[...,:3]+.004)/(O[...,:3]+.004),.1,6).astype(np.float32),g=g[...,None],p=(u0-X0,v0-Y0-.25*k),k=k,f=cv2.GaussianBlur(((Zo>z-3.5)|(s.ix[sl]==8)).astype(np.float32),(0,0),.6)); print(s.name,'moored sail boat',X0,Y0,X1,Y1,int(on.sum()))
    def rock(s,C,t):
        """the moored boat at the moment t"""
        b=s.MB; sl=b['sl']; q=C[sl]; a=np.radians(.62)*(np.sin(t*1.05)+.45*np.sin(t*1.9+1.3)); dy=.055*b['k']*np.sin(t*1.35+.6); dx=.05*b['k']*np.sin(t*.55); c_,s_=np.cos(a),np.sin(a); u,v=b['p']; M=np.float32([[c_,-s_,u+dx-c_*u+s_*v],[s_,c_,v+dy-s_*u-c_*v]]); n=(q.shape[1],q.shape[0]); A=cv2.warpAffine(b['a'],M,n,flags=cv2.INTER_LINEAR)*b['f']; W_=cv2.warpAffine(b['c'],M,n,flags=cv2.INTER_LINEAR)*b['f'][...,None]; C[sl]=q*(1-A[...,None])+W_
        return C
    def sail(s,C,t):
        for i,(d,X0,Y0,u,v,vx,vy,b,z,_) in enumerate(s.BO):
            h,w=d.shape[:2]; pad=int(abs(vx)*s.T/2+8); a=np.radians(b)*(np.sin(t*1.15+i*2.)+.4*np.sin(t*2.3+i)); dx,dy=vx*(t-s.T/2),vy*(t-s.T/2)+.25*np.sin(t*1.5+i); c_,s_=np.cos(a),np.sin(a); M=np.float32([[c_,-s_,u+pad+dx-c_*u+s_*v],[s_,c_,v+pad+dy-s_*u-c_*v]]); r=cv2.warpAffine(d.astype(np.float32),M,(w+2*pad,h+2*pad),flags=cv2.INTER_LINEAR); xa,ya=X0-pad,Y0-pad; x0,y0,x1,y1=max(xa,0),max(ya,0),min(xa+w+2*pad,s.W),min(ya+h+2*pad,s.H); r=r[y0-ya:y1-ya,x0-xa:x1-xa]; sl=np.s_[y0:y1,x0:x1]; f=((s.Z[sl]>z-12)|(s.ix[sl]==8)).astype(np.float32); C[sl]=np.maximum(C[sl]+r*cv2.GaussianBlur(f,(0,0),.6)[...,None],0)
        return C
    # ------------------------------------------------ what houses and trees keep dark anyway
    def empty(s):
        p=s.dir+'empty.exr'; s.A0=None; s.A0_=None
        if os.path.exists(p): Q=rd(p); s.A0_=np.clip(Q[pick(Q,'Combined.A')],0,1)
    def parts(s,f):
        """list of (region, what comes through, light of the moving things, their depth)"""
        if s.A0 is None and s.A0_ is not None: s.A0=np.clip(oidn.clean(s.A0_),0,.97)
        if 'rep' in s.c:                                                                    # two coaches further back the train looks the same again: the later pictures come from the earlier ones
            last,k=s.c['rep']
            if f>last: return s.tail(s.parts(f-k*-(-(f-last)//k)),f)
            if f>last-16: w=(f-last+16)/17.; return s.blend(s.real(f),s.tail(s.parts(f-k),f),w)
        return s.real(f)
    def last(s,f):
        """coverage of the end of the last coach from its real shape, with the smear of the open shutter: (region, 0 to 1) or None"""
        if not hasattr(s,'TL'): q=np.load(B+'geo/tail.npz'); s.TL=(q['v'].astype(np.float64),q['t'])
        from ras import fill
        v,t=s.TL; d0,sp=s.c['train']; up=3; acc=None; box=None
        for u in np.linspace(-.5,.5,5)*s.c.get('shutter',.5):
            d=d0+sp*(f+u)-15.9-18.9*7; a,b=rail([d+6.5])[0][0],rail([d-6.5])[0][0]; y=(a-b)/np.linalg.norm(a-b); c=(a+b)/2; X=np.empty_like(v); X[:,:2]=c+v[:,:1]*np.array([y[1],-y[0]])+v[:,1:2]*y; X[:,2]=v[:,2]+RZ; X-=s.E; z=X@s.F; z_=np.maximum(z,.4); P=np.stack([s.W/2+s.FL*(X@s.R)/z_,s.H/2-s.FL*(X@s.U)/z_],-1); T_=t[(z[t]>.5).all(1)]
            if box is None:
                if not len(T_): return None
                q=P[np.unique(T_)]; lo,hi=np.maximum(np.floor(q.min(0)).astype(int)-6,0),np.minimum(np.ceil(q.max(0)).astype(int)+7,[s.W,s.H])
                if hi[0]-lo[0]<3 or hi[1]-lo[1]<3: return None
                box=lo,hi; acc=np.zeros(((hi[1]-lo[1])*up,(hi[0]-lo[0])*up),np.float32); zm=float(np.median(z[np.unique(T_)]))
            m=np.zeros(acc.shape,np.uint8); fill(m,(P-lo)*up,T_)
            acc+=m/5.
        lo,hi=box; m=cv2.resize(acc,(hi[0]-lo[0],hi[1]-lo[1]),interpolation=cv2.INTER_AREA); co=s.V.get('fstop'); r=0 if not co else .3*s.FL*(18/np.tan(np.radians(s.V['fov']/2))/co/1e3)*abs(1/zm-1/s.V.get('focus',s.V.get('d',50.))); m=cv2.GaussianBlur(m,(0,0),r) if r>.35 else m; return np.s_[lo[1]:hi[1],lo[0]:hi[0]],m
    def tail(s,L,f):
        """nothing runs behind the last coach: up to six metres before its end everything stays, from there on only what its own outline covers"""
        d0,v=s.c['train']; e=d0+v*f-157.65; O=[]; M=s.last(f) if e>-3 else None; W_=np.zeros((s.H,s.W),np.float32)
        if M: W_[M[0]]=M[1]
        for sl,T,c,z in L:
            m=T<.9995
            if e>-3 and m.any():
                X=(s.E+s.D[sl][m].astype(float)*np.minimum(z[m],1e4)[:,None])-np.array([*CC,0.]); on=np.zeros(T.shape,bool); on[m]=(z[m]<9e3)&(np.abs(np.hypot(X[:,0],X[:,1])-R)<1.75)&(X[:,2]>RZ-.3)&(X[:,2]<RZ+4.6)
                if on.any():                                                            # blurred twigs, railings and soft edges carry another depth: they take the place on the line from the train beside them
                    a=np.degrees(np.arctan2(X[:,1],X[:,0])); a0=np.degrees(np.arctan2(*(rail([0.])[0][0]-np.asarray(CC))[::-1])); d=np.zeros(T.shape,np.float32); d[m]=np.radians((a-a0+180)%360-180)*R; _,lb=cv2.distanceTransformWithLabels((~on).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); u=np.zeros(lb.max()+1,np.int64); u[lb[on]]=np.flatnonzero(on); d=d.ravel()[u[lb]]; k=np.where(m,np.maximum(np.clip((d-e-6.)/.3,0,1),W_[sl]),0).astype(np.float32); T=1-(1-T)*np.where(m,k,1.); c=c*np.where(m,k,1.)[...,None]
            O.append((sl,T.astype(np.float32),c.astype(np.float32),z))
        return O
    def blend(s,A,B,w):
        """from the rendered coaches to the repeated ones, softly"""
        b=[q[0] for q in A+B]
        if not b: return []
        y0,y1,x0,x1=min(q[0].start for q in b),max(q[0].stop for q in b),min(q[1].start for q in b),max(q[1].stop for q in b); T=np.zeros((y1-y0,x1-x0),np.float32); c=np.zeros((y1-y0,x1-x0,3),np.float32); Z=np.full(T.shape,1e10,np.float32)
        for L,k in((A,1-w),(B,w)):
            t=np.ones_like(T); q_=np.zeros_like(c)
            for sl,T_,c_,z in L: q=np.s_[sl[0].start-y0:sl[0].stop-y0,sl[1].start-x0:sl[1].stop-x0]; t[q]=T_; q_[q]=c_; Z[q]=np.minimum(Z[q],np.where(T_<.98,z,1e10))
            T+=t*k; c+=q_*k
        return [(np.s_[y0:y1,x0:x1],T,c,Z)]
    def real(s,f,plain=False):
        n=s.dir+f'{f:04d}.npy'
        if not os.path.exists(n):
            if not hasattr(s,'have'):                                                       # pictures that were not rendered are made from the two beside them
                import glob; s.have=sorted(int(os.path.basename(q)[:4]) for q in glob.glob(s.dir+'[0-9][0-9][0-9][0-9].npy')); s.btw=None
                if 'train' in s.c and not s.c.get('deep'): from between import Between; s.btw=Between(s,s.c['train'][1],s.c['train'][0])
                elif 'train' in s.c: from moves import Moves; s.btw=Moves(s,s.c['train'],s.V.get('sun',160.),s.V.get('el',37.))
                elif 'clip' in s.c: from moves import Moves; s.btw=Moves(s,s.c['clip'],s.V.get('sun',160.),s.V.get('el',37.))
            if s.btw is None: return []
            at=lambda q:q-1000 if q>=900 else q; lo,hi=[q for q in sorted(s.have,key=at) if at(q)<at(f)],[q for q in sorted(s.have,key=at) if at(q)>at(f)]             # 900 to 999: the moments before picture 0
            if not lo or not hi: return s.parts(lo[-1] if lo else hi[0]) if 'clip' in s.c and s.have else []
            if 'rep' in s.c and s.c['rep'][0]-s.c['rep'][1]<=f:                             # these come back later in the scene: keep them
                p=s.dir+f'mid/{f:04d}.npz'
                if os.path.exists(p):
                    q=np.load(p); o=0. if 'ok' in q.files else float(s.E[:2]@s.F[:2]); return [(np.s_[int(b[0]):int(b[1]),int(b[2]):int(b[3])],q[f'T{i}'].astype(np.float32),q[f'c{i}'].astype(np.float32),np.where(q[f'z{i}']<1e9,q[f'z{i}']-o,1e10).astype(np.float32)) for i,b in enumerate(q['b'])]          # older files measured from the wrong point
                L=s.btw.make(f,lo[-1],hi[0],s.real); os.makedirs(s.dir+'mid',exist_ok=True); t_=p[:-4]+f'_{os.getpid()}.npz'; np.savez(t_,ok=1,b=np.array([[sl[0].start,sl[0].stop,sl[1].start,sl[1].stop] for sl,_,_,_ in L]).reshape(-1,4),**{f'{k}{i}':v.astype(np.float16) if k!='z' else v for i,(sl,T,c,z) in enumerate(L) for k,v in(('T',T),('c',c),('z',z))}); os.replace(t_,p); return L
            return s.over(s.btw.make(f,lo[-1],hi[0],lambda g:s.real(g,True)),s.single(f))
        L=s.files(s.dir,f); return L if plain else s.over(L,s.single(f))          # single bodies with a steady grain lie over the rest here too
    def single(s,f):
        """big things and near people that were rendered for this very picture, from one or more folders"""
        O=[]
        for t in('',*[t for t in s.c.get('more','').split(',') if t]):
            L=s.files(MO(t) if t else s.dir[:-1]+'p/',f); w=s.c.get('own',{}).get(t); O+=[(*q,s.nearest(w,f,q[0][0])) for q in L] if w else L
        return O
    def nearest(s,names,f,sl):
        """how far away the front of these vehicles is, if they are to be seen in this part of the picture. What stands or drives in front of them stays as it was in the pieces below, so that nothing is sharper in one half than in the other"""
        import moves
        if not hasattr(s,'dr_'): s.dr_={}
        if names not in s.dr_: s.dr_[names]=[o for o in moves.load(s.c['clip']) if isinstance(o,moves.Drive) and o.n in names.split(',')]; assert s.dr_[names],names
        r=[]
        for o in s.dr_[names]:
            h=o.h; P=np.array([[x,y,v,1.] for x in(-h[0],h[0]) for y in(-h[1],h[1]) for v in(0.,h[2])])@o.at(f).T; X=P[:,:3]-s.E; z=X@s.F; n=z>.5
            if not n.any(): continue
            u,v=s.W/2+s.FL*(X[n]@s.R)/z[n],s.H/2-s.FL*(X[n]@s.U)/z[n]
            if u.max()>sl[1].start and u.min()<sl[1].stop and v.max()>sl[0].start and v.min()<sl[0].stop: r.append(z.min())
        return float(min(r))-.3 if r else None
    def files(s,D,f):
        """the rendered pieces of one picture"""
        n=D+f'{f:04d}.npy'
        if not os.path.exists(n): return []
        O=[]
        for i,b in enumerate(np.atleast_2d(np.load(n))):
            p=D+f'{f:04d}'+(f'_{i}' if i else '')+'.exr'
            if b[2]<=b[0] or not os.path.exists(p): continue
            Q=rd(p); c=xyz(Q,'Combined'); a=np.clip(Q[pick(Q,'Combined.A')],0,1); h,w=a.shape; x0=min(max(cutpx(b[0],s.W),0),s.W-w); y0=min(max(s.H-cutpx(b[1],s.H)-h,0),s.H-h); sl=np.s_[y0:y0+h,x0:x0+w]
            if s.A0 is not None: a=np.clip(1-(1-a)/(1-s.A0[sl]),0,1).astype(np.float32)          # what is in the shade already does not get darker: from here on only what the moving things add
            d=oidn.clean(a) if min(h,w)>=8 else a; fl=cv2.blur(((a>.004)&(a<.996)).astype(np.float32),(3,3)); d=slits(a,rim(c,a,np.clip(np.where(fl<.01,a,d),0,1))); z=Q[[k for k in Q if k.endswith('Depth.Z') or k.endswith('Depth.V')][0]]; k3=np.ones((3,3),np.uint8); q=cv2.morphologyEx(d,cv2.MORPH_CLOSE,k3); m=~panes(d)&(d>.45)&(d<.985)&(q>.96)&(cv2.erode(a,k3)>.3)&(cv2.erode(s.Z[sl],k3)>cv2.erode(z,k3)*.985); c=np.where(m[...,None],c*(q/np.maximum(d,.4))[...,None],c); d=np.where(m,q,d); T=1-d
            if s.A0 is not None: u=(1-np.clip(T,0,1)).astype(np.float32); on=cv2.dilate((lum(c)[...,0]>1e-4).astype(np.uint8),np.ones((3,3),np.uint8))>0; b_=cv2.bilateralFilter(cv2.bilateralFilter(u,9,.09,2.6),9,.05,2.6); v=np.where(b_<.10,np.maximum(b_-.02,0)*1.25,b_); T=1-np.where(on,u,v)
            g_=s.ghost(f); T=np.where(g_[sl]&(1-T<.42),1,T) if g_ is not None else T; c=np.where((g_[sl]&(T>.999))[...,None],0,c) if g_ is not None else c
            e=np.minimum(np.minimum(s.xx[:h,:w]+(1e3 if x0==0 else 0),w-1-s.xx[:h,:w]+(1e3 if x0+w>=s.W else 0)),np.minimum(s.yy[:h,:w]+(1e3 if y0==0 else 0),h-1-s.yy[:h,:w]+(1e3 if y0+h>=s.H else 0))); e=np.clip(e/9.,0,1)
            if D!=s.dir: O.append(((sl,np.clip(T,0,1).astype(np.float32),np.maximum(c,0),z),e.astype(np.float32))); continue
            T=1-(1-np.clip(T,0,1))*e; O.append((sl,T.astype(np.float32),np.maximum(c,0)*e[...,None],z))
        return O
    def over(s,L,P):
        """pieces that were rendered for a picture whose rest is worked out from its neighbours"""
        if not P: return L
        b=[q[0] for q in L]+[q[0][0] for q in P]; y0,y1,x0,x1=min(q[0].start for q in b),max(q[0].stop for q in b),min(q[1].start for q in b),max(q[1].stop for q in b); T=np.ones((y1-y0,x1-x0),np.float32); c=np.zeros((y1-y0,x1-x0,3),np.float32); Z=np.full(T.shape,1e10,np.float32); at=lambda sl:np.s_[sl[0].start-y0:sl[0].stop-y0,sl[1].start-x0:sl[1].stop-x0]
        for sl,T_,c_,z in L: q=at(sl); c[q]=c[q]*T_[...,None]+c_; T[q]*=T_; Z[q]=np.where(T_<.98,np.minimum(Z[q],z),Z[q])
        for (sl,T_,c_,z),e,*lim in P:
            q=at(sl)
            if lim and lim[0] is not None: g=s.Z[sl]*.985; o=((Z[q]<np.minimum(lim[0],g))&(T[q]<.985)|(z<np.minimum(lim[0],g))&(T_<.985)).astype(np.uint8); e=e*(1-cv2.GaussianBlur(cv2.dilate(cv2.morphologyEx(o,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8)),np.ones((3,3),np.uint8)).astype(np.float32),(0,0),.7))
            T[q]=T[q]*(1-e)+T_*e; c[q]=c[q]*(1-e[...,None])+c_*e[...,None]; Z[q]=np.where(e>.5,z,Z[q])
        return [(np.s_[y0:y1,x0:x1],T,c,Z)]
    def ghost(s,f):
        """in a few early pictures the fine hair of one man's arms hung beside him: where that was (file ghost.txt: clip, walker, first and last picture)"""
        p=s.dir+'ghost.txt'
        if not os.path.exists(p): return None
        n,a,b=open(p).read().split()
        if not int(a)<=f<=int(b): return None
        import moves
        if not hasattr(s,'gh_'): s.gh_=[o for o in moves.load(s.c['clip']) if getattr(o,'n','')==n][0]; q=np.load(B+f'lib/walk/{n}.npz'); bn=[str(x) for x in q['bn']]; s.gh_.hd=bn.index('head'); k=[i for i,x in enumerate(bn) if x.startswith('lowerarm')]; top=np.take_along_axis(s.gh_.i,s.gh_.q.argmax(1)[:,None],1)[:,0]; s.gh_.fa=np.isin(top,k)
        o=s.gh_; u=(o.dist(f)/o.S)%1.*len(o.D); i=int(u); w=u-i; D=o.D[i%len(o.D)]*(1-w)+o.D[(i+1)%len(o.D)]*w; x=o.p[o.fa]@D[o.hd].T; M=o.at(f); X=x@M[:3,:3].T+M[:3,3]-s.E; z=X@s.F; x_,y_=s.W/2+s.FL*(X@s.R)/z,s.H/2-s.FL*(X@s.U)/z; m=np.zeros((s.H,s.W),np.uint8); L_=(x@np.array([1.,0,0]))<np.median(x[:,0])
        for q in(L_,~L_):
            if q.sum()>2: cv2.fillConvexPoly(m,cv2.convexHull(np.stack([x_[q],y_[q]],1).astype(np.int32)),1)
        return cv2.dilate(m,np.ones((9,9),np.uint8))>0
    # ------------------------------------------------ shadow of the train, from the shape of the line and the place of every pixel
    def rails(s):
        from scipy.spatial import cKDTree
        p=s.dir+'shade2.npz'; S_=rd(s.dir+'sunny.exr'); r=np.clip(np.maximum(xyz(S_,'Combined'),0)/np.maximum(s.PC[...,:3],1e-5),0,1).astype(np.float32); s.SUN=s.PC[...,:3]*np.minimum(cv2.bilateralFilter(cv2.bilateralFilter(np.ascontiguousarray(r),5,.34,1.7),5,.22,1.7),.97)          # the share of the sun without its noise
        if not os.path.exists(p):
            dd=np.arange(-60,420,.05); q,t,n=rail(dd); K=cKDTree(q); az,el=np.radians(s.V.get('sun',152)),np.radians(s.V.get('el',37)); S=np.array([np.sin(az+np.pi)*np.cos(el),np.cos(az+np.pi)*np.cos(el),np.sin(el)])*1.; S[:2]*=-1
            ok=(s.PC[...,3]>.02)&(s.Z<2500); I=np.flatnonzero(ok); X=(s.E+s.D.reshape(-1,3)[I].astype(float)*s.Z.reshape(-1)[I][:,None]); h=(RZ+2.6-X[:,2])/S[2]; Y=X[:,:2]+S[:2]*h[:,None]; r,_=K.query(Y,distance_upper_bound=9.); k=np.isfinite(r)&(X[:,2]<RZ+3.9); I,X=I[k],X[k]; g=np.random.default_rng(2); E_=lambda v:np.full((len(I),8),v,np.float32); LO,HI,LB,HB=E_(1e4),E_(-1e4),E_(1e4),E_(-1e4)
            for j in range(8):
                o=g.normal(0,1,3); o-=S*(o@S); o*=np.tan(np.radians(.27))*np.sqrt(g.random())/np.linalg.norm(o); v=S+o; X_=X+(s.R*g.uniform(-.5,.5)+s.U*g.uniform(-.5,.5))*(s.Z.reshape(-1)[I]/s.FL)[:,None]
                for z in np.r_[RZ+.12,RZ+.3,RZ+.48,RZ+.66,np.linspace(RZ+.80,RZ+3.95,13)]:                 # wheels and gear below the floor, then the body
                    h=(z-X_[:,2])/v[2]; Y=X_+v*h[:,None]; r,i=K.query(Y[:,:2],distance_upper_bound=1.5); low=z<RZ+.7; hw=1.08 if low else 1.42 if z<RZ+3.2 else 1.42-(z-RZ-3.2)*.55; k=(h>.02)&(r<hw); d=np.where(k,dd[np.minimum(i,len(dd)-1)],0); a,b=(LB,HB) if low else (LO,HI); a[k,j]=np.minimum(a[k,j],d[k]); b[k,j]=np.maximum(b[k,j],d[k])
            u=(HI>-1e3).any(1)|(HB>-1e3).any(1); I,LO,HI,LB,HB=I[u],LO[u],HI[u],LB[u],HB[u]; ok=(s.PC[...,3]>.5)&(s.Z<400); J=np.flatnonzero(ok); X=(s.E+s.D.reshape(-1,3)[J].astype(float)*s.Z.reshape(-1)[J][:,None]); r,i=K.query(X[:,:2],distance_upper_bound=4.); z=X[:,2]-RZ; k=np.isfinite(r)&(z<3.)&(z>-.95)&(r<3.2); J,r,z,d=J[k],r[k],z[k],dd[i[k]]
            a,e,hh=np.maximum(r-1.42,0),np.maximum(1.42-r,0),np.maximum(3.9-z,.01); ao=np.where(r<1.42,1-.5*(1-e/np.sqrt(e*e+.56)),.5*(1-a/np.sqrt(a*a+hh*hh)))*np.clip((3.2-r)/.6,0,1)*np.clip((1.2-z)/.5,0,1)                              # how much of the sky the train hides from the ballast
            np.savez(p,I=I,LO=LO,HI=HI,LB=LB,HB=HB,J=J,dj=d.astype(np.float32),ao=ao.astype(np.float32)); print(s.name,'shadow pixels',len(I),'near the rails',len(J))
        q=np.load(p); s.SH={k:q[k] for k in q.files}
        k_=np.ones((7,7),np.uint8); lo=cv2.erode(s.Z,k_); s.mix_=cv2.dilate(((lo<20)&(cv2.dilate(np.minimum(s.Z,500),k_)>lo*1.4)).astype(np.uint8),np.ones((5,5),np.uint8))>0                    # blurred twigs close to the camera: leaf and ground share the pixel
        if s.c.get('blades'): s.mix_=np.zeros_like(s.mix_)                                          # single stalks have their own way, see blades.py
        w=((s.Z<20)&(s.ix==9)&s.mix_).astype(np.float32); g=cv2.GaussianBlur(w,(0,0),4.); s.leafc=np.where(g[...,None]>.02,cv2.GaussianBlur(s.PC[...,:3]*w[...,None],(0,0),4.)/np.maximum(g,1e-3)[...,None],s.PC[...,:3]).astype(np.float32)
    def shade(s,C,f):
        """vehicles as intervals on the line; the picture is open a quarter of a frame before and after. The sun's share goes with the shadow, the light of the sky with the piece of sky that is hidden"""
        d0,v=s.c['train']; Q=s.SH; sh=np.zeros(Q['LO'].shape,np.float32)
        for u in(-.2,-.07,.07,.2):
            d=d0+v*(f+u); occ=np.zeros(Q['LO'].shape,bool); on=Q['HI']>-1e3; ob=Q['HB']>-1e3; gear=np.zeros_like(occ)
            for i in range(9):
                m,h=(d,6.75) if i==0 else (d-15.9-18.9*(i-1),9.32); occ|=on&(Q['HI']>m-h)&(Q['LO']<m+h)
                for c_,w_ in(((-3.1,1.7),(3.1,1.7)) if i==0 else ((-6.5,1.25),(6.5,1.25))): occ|=ob&(Q['HB']>m+c_-w_)&(Q['LB']<m+c_+w_)
                gear|=ob&(Q['HB']>m-4.)&(Q['LB']<m+4.)
            sh+=np.maximum(occ,gear*.55)/4.
        def clean(M): a=M.reshape(s.H,s.W); b=np.where(s.Z>30,cv2.GaussianBlur(cv2.medianBlur(a,5),(0,0),.8),cv2.GaussianBlur(a,(0,0),.7)); return np.where(s.mix_,cv2.GaussianBlur(a,(0,0),3.),b).ravel()                                                    # rails of a railing are thinner than a pixel far away
        m_=np.zeros(s.H*s.W,np.float32); m_[Q['I']]=sh.mean(1); m_=clean(m_); a,b=d0+v*f+6.75,d0+v*f-15.9-18.9*7-9.4; w=np.clip((a+1.-Q['dj'])/2.,0,1)*np.clip((Q['dj']-b+1.)/2.,0,1); n_=np.zeros(s.H*s.W,np.float32); n_[Q['J']]=Q['ao']*w; n_=clean(n_)
        F=C.reshape(-1,C.shape[-1]); I=np.flatnonzero((m_>.004)|(n_>.004)); A=F[I,:3]; SU=np.minimum(s.SUN.reshape(-1,3)[I],A); F[I,:3]=SU*(1-m_[I])[:,None]+(A-SU)*(1-n_[I])[:,None]; return F.reshape(C.shape)
    def afar(s):
        """far land and sky, with a few pixels of what stands right beside them, because the haze is smoothed over five pixels"""
        if not hasattr(s,'FAR_'): s.FAR_=cv2.dilate((s.Z>=300).astype(np.uint8),np.ones((13,13),np.uint8))>0; s.FAR_&=~s.gm if s.gm is not None else True
        return s.FAR_
    def twigs(s,q,T,c,z,sl):
        """pixels that a twig, a mast or a rail in front of the train shares with the open sky: (which, depth of the train, share of the sky, light of the train)"""
        no=np.zeros(T.shape,bool),z,None,c; m=(T<.9995)&(z<9e3)
        if not m.any(): return no
        X=(s.E+s.D[sl][m].astype(float)*z[m][:,None])-np.array([*CC,0.]); on=np.zeros(T.shape,bool); on[m]=(np.abs(np.hypot(X[:,0],X[:,1])-R)<1.75)&(X[:,2]>RZ-.3)&(X[:,2]<RZ+4.6)        # here the train itself is seen; twigs in front of it carry their own depth, they take that of the train beside them
        if not on.any(): return no
        d,lb=cv2.distanceTransformWithLabels((~on).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); u=np.zeros(lb.max()+1,np.int64); u[lb[on]]=np.flatnonzero(on); zt=np.where(d<16,z.ravel()[u[lb]],1e9).astype(np.float32)
        a=q[...,3]; zf=cv2.erode(s.Z[sl].astype(np.float32),np.ones((3,3),np.uint8)); k5=np.ones((5,5),np.uint8); near=(zt<3e4)&(zf<zt-np.maximum(.25,.002*zt)); K=(near|((zt<3e4)&(cv2.dilate((near&(a>.02)).astype(np.uint8),k5)>0)))&(a<.995)&(T>.002)&(T<.998)
        # beside the twigs the train is either whole or not there: where it is whole, no sky may shine through between twig and train
        free=((cv2.dilate((near&(a>.02)).astype(np.uint8),np.ones((3,3),np.uint8))==0)&(zt<3e4)).astype(np.float32); G=lambda v: cv2.GaussianBlur(v,(0,0),4.); w=np.maximum(G(free),1e-4); t=G((1-T)*free)/w; l=G(c*free[...,None])/np.maximum(G((1-T)*free),1e-4)[...,None]
        o=np.clip(T-a,0,1); n=np.where((t>.9)&(w>.02),np.minimum(o,np.maximum((1-a)*(1-t),0)),o); return K,zt,n.astype(np.float32),np.where(K[...,None],c+(o-n)[...,None]*l,c).astype(np.float32)
    # ------------------------------------------------ one picture
    def frame(s,f,raw=False):
        t=(f-1000 if f>=900 else f)/FPS; L=s.parts(f); calm=None; near=np.zeros((s.H,s.W),np.uint8); S=dict(s.P); Z=s.Z; M=s.P[s.mk]; mz=[]
        if L:
            Z,M=Z.copy(),M.copy()
            for sl,T,c,z in L: m=(z<s.Z[sl]-np.maximum(.12,.004*z))&(T<.55); near[sl]|=m; m=m&~s.afar()[sl]; Z[sl]=np.where(m,z,Z[sl]); M[sl]=np.where(m,z/6e4,M[sl]); mz.append((sl,m,z))
            calm=s.quiet(L,near,f)
        C=s.glint(s.PC.copy(),t)
        if s.BO: C=s.sail(C,t)
        if s.MB: q=C[s.MB['sl']]; q[...,:3]*=1+(s.MB['r']-1)*s.MB['g']                         # mirror image in the water
        if s.lk is not None: C[...,:3]=s.waves(C[...,:3],t)
        if s.MB: C=s.rock(C,t)
        if s.WL: C=s.dry(C,t)
        if s.c.get('mist'):
            C,M=s.sway(s.flow(C,t),t,calm,s.P[s.mk])
            for sl,m,z in mz: M[sl]=np.where(m,z/6e4,M[sl])
        else: C=s.sway(s.flow(C,t),t,calm)
        C=np.maximum(C,0)
        if s.FA is not None: C=s.mist(s.fallen(C,f),t)
        if s.BL is not None and L: b0=blades.plain(s.BL,C)
        if 'train' in s.c: C=s.shade(C,f)
        if s.BL is not None and L: L,C=blades.clear(s.BL,L,C,b0)
        if 'train' in s.c:                                                                  # where a twig hangs in front of the train, only the twig may shine through, not the ground behind the train
            TW=[s.twigs(C[sl],T,c,z,sl) for sl,T,c,z in L]
            for (sl,T,c,z),tw in zip(L,TW):
                m=s.mix_[sl]
                if m.any(): w=np.clip(cv2.GaussianBlur(1-T,(0,0),4.)*2.2-.25,0,1)*cv2.GaussianBlur(m.astype(np.float32),(0,0),1.5)*~tw[0]; q=C[sl]; q[...,:3]=q[...,:3]*(1-w[...,None])+s.leafc[sl]*w[...,None]
        over=[]
        for i_,(sl,T,c,z) in enumerate(L):                                                  # in front of the near ground the thing shares its light; in front of the far land it is laid over the land after the haze
            q=C[sl]; F_=s.afar()[sl]
            if F_.any(): z_=cv2.erode(np.minimum(z,1e9).astype(np.float32),np.ones((5,5),np.uint8)); z_=np.where(z_<3e4,z_,np.where(s.Z[sl]<3e4,s.Z[sl],0.)); over.append((sl,np.where(F_,T,1.).astype(np.float32),np.where(F_[...,None],c,0.).astype(np.float32),z_.astype(np.float32)))
            N_=~F_; T_=np.where(N_,T,1.).astype(np.float32); K_,zt,sh,c2=TW[i_] if 'train' in s.c else (None,)*4
            if K_ is not None and K_.any():                                                 # a twig or a rail in front of the train, open sky behind the train: the twig keeps all its light, and only what neither twig nor train covers is sky
                a_=q[...,3]; f_=np.clip(T/np.maximum(a_,1e-3),0,1); a2=1-sh; k_=K_[...,None]; o_=np.where(N_[...,None],s.through(q[...,:3],T,c,z,sl)+c,q[...,:3]); m_=M[sl]; m_[K_]=((1-a2)+a2*zt/6e4)[K_]; M[sl]=m_
                q[...,:3]=np.where(k_,q[...,:3]*f_[...,None]+c2,o_); q[...,3]=np.where(K_,a2,1-(1-a_)*T_)
                if F_.any(): sl_,t_,c_,z_=over[-1]; over[-1]=(sl_,np.where(K_,1.,t_).astype(np.float32),np.where(k_,0.,c_).astype(np.float32),z_)
            else: q[...,:3]=np.where(N_[...,None],s.through(q[...,:3],T,c,z,sl)+c,q[...,:3]); q[...,3]=1-(1-q[...,3])*T_
            C[sl]=q
        for i,k in enumerate(s.CK): S[k]=C[...,i]
        S[s.zk]=Z; S[s.mk]=M; ik=[k for k in S if 'Index' in k][0]; S[ik]=np.where((near>0)&~s.afar(),0,S[ik]); sky=None
        if s.SKY is not None: g=1.02; o=-1.4*s.k*(t-s.T/2); sky=cv2.warpAffine(s.SKY,np.float32([[g,0,(1-g)*s.W/2+o-g*s.pad[0]],[0,g,(1-g)*s.H/2-g*s.pad[1]]]) if s.pad else np.float32([[g,0,(1-g)*s.W/2+o],[0,g,(1-g)*s.H/2]]),(s.W,s.H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        kv={**s.kv,**{k:v for k,v in s.c.items() if k in GK+DK and k not in('look','view')}}; X,_=compose(S,sky,s.c['ev'],.62,over=over,**{k:v for k,v in kv.items() if k not in GK+DK}); gr=np.where(near>0,0,s.green); mv=None
        if s.c.get('soft') and L:                                                           # what rushes past close to the camera gets less of the final sharpening
            mv=np.zeros((s.H,s.W),np.float32)
            for sl,T,c,z in L: mv[sl]=np.maximum(mv[sl],1-T)
            mv=cv2.GaussianBlur(cv2.dilate(mv,np.ones((5,5),np.uint8)),(0,0),1.5)*s.c['soft']
        Y=develop(X,seed=f,soft=mv,leaves=gr if s.c.get('leaves') else None,**{k:v for k,v in kv.items() if k in GK+DK});
        if raw: return X
        for m in s.men: Y=m(Y,t,near)
        return Y
BOATS=[(-60,2520,2.0,1.5,.9),(-335,2760,2.5,1.4,.9),(150,3060,1.7,1.5,.9),(-120,3500,2.2,1.5,.9),(-560,3900,2.4,1.5,.9)]          # x, y, heading, metres per second, roll in degrees
_S=None
def _prep(f): _S.parts(f); return 0
def _one(f):
    t=time.time(); Y=_S.frame(f); o=OUT_+f'{f:04d}.jpg'; cv2.imwrite(o,(Y[...,::-1]*255+.5).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,97]); return f,time.time()-t
if __name__=='__main__':
    a=sys.argv[1:]; kv={k:v for k,v in (x.split('=',1) for x in a if '=' in x)}; a=[x for x in a if '=' not in x]; name=a[0]; n=CLIPS[name]['n']; f0,f1=(int(a[1]),int(a[2])) if len(a)>2 else (0,n); OUT_=B+'out/cut/'+kv.get('out',name)+'/'; os.makedirs(OUT_,exist_ok=True); t=time.time(); _S=Scene(name); print('scene ready',round(time.time()-t,1),flush=True)
    miss=[f for f in range(5,n) if not os.path.exists(_S.dir+f'{f:04d}.npy')]
    if 'train' in _S.c and miss and not os.path.exists(_S.dir+'open3.npz'):
        with Pool(1) as p: p.apply(_prep,(miss[0],))
    print('in-between ready',round(time.time()-t,1),flush=True)
    F=[int(q) for q in kv['only'].split(',')] if 'only' in kv else [f for f in range(f0,f1) if not ('new' in kv and os.path.exists(OUT_+f'{f:04d}.jpg'))]; NW=int(kv.get('workers',2))
    with Pool(NW) as p:
        for i,(f,d) in enumerate(p.imap_unordered(_one,F,chunksize=int(kv.get('chunk',8 if 'train' in _S.c else 1)))): i%25==0 and print('frame',f,round(d,1),'s',flush=True)
    print('DONE',name,len(F),round(time.time()-t,1),'s')
