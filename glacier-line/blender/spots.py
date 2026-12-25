"""finds specks that only appear when the people of a ride move: points that stand out from their surroundings more than anything close by did in the picture at rest. The land behind the panes is one plain colour here, so every fault shows.
args: coach|window folder(RC|RW) pictures [out.jpg = before and after, close up] [new=1 (read the layers again) land= ev= n= code=another alive.py old=1 (without the light through the panes)]"""
import sys,time,math,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from dark import *; import cv2; import importlib.util as iu; from layout import *
a=[x for x in sys.argv[1:] if '=' not in x]; kv=dict(x.split('=',1) for x in sys.argv[1:] if '=' in x)
sp=iu.spec_from_file_location('alv',kv.get('code',__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/py/alive.py')); m_=iu.module_from_spec(sp); sp.loader.exec_module(m_); Alive=m_.Alive
B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/out/'; view,tag=a[:2]; F=[int(v) for v in a[2].split(',')]; out=a[3] if len(a)>3 else None; cv2.setNumThreads(1); W=1920
n=B+f'hd/mv_{tag}.npz'; os.makedirs(B+'hd',exist_ok=True)
if not os.path.exists(n) or 'new' in kv:                                                  # the coach at rest from its layers, kept for the next time
    def lay(p): P=rd(p); return P,np.stack([P[pick(P,f'Combined.{c}')] for c in 'RGB'],-1).astype(np.float32)
    P,R=lay(B+f'mo/{tag}/fine_r.exr'); H_=round(R.shape[0]*W/R.shape[1]); R=cv2.resize(R,(W,H_),interpolation=cv2.INTER_AREA); P,U=lay(B+f'mo/{tag}/u0060.exr'); P,T=lay(B+f'mo/{tag}/t0060.exr'); np.savez(n,I=(R+U).astype(np.float32),T=np.clip(T,0,1).astype(np.float32),Z=P[[k for k in P if k.endswith('Depth.Z')][0]].astype(np.float32),ix=P[[k for k in P if 'Index' in k][0]].astype(np.float32)); del P,R,U,T
q=np.load(n); I,T,Z,ix=[q[k] for k in('I','T','Z','ix')]; FL=W/2/math.tan(math.radians(VIEWS[view]['fov']/2)); kw=dict(T=T) if 'old' not in kv else {}; A=Alive(ix,Z,FL,mm=9. if view=='coach' else 7.,heads=B+f'mo/{tag}/heads.npz',plan=view,**kw)
land=np.array([float(v) for v in kv.get('land','.30,.55,.62').split(',')],np.float32); ev=float(kv.get('ev',1.3 if view=='coach' else .72)); X=np.dstack([I,T]).astype(np.float32)
def pic(Y): C=(Y[...,:3]+Y[...,3:6]*land)*ev; C=np.clip(C/(1+.35*C),0,1)**(1/2.2); return (C*255).astype(np.uint8)
def st(P): return np.abs(P.astype(np.int16)-cv2.medianBlur(P,5).astype(np.int16)).max(-1).astype(np.uint8)
P0=pic(X); e0=st(P0); al=cv2.dilate(e0,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(23,23))); tot=0; tiles=[]
if 'norest' not in kv:                                                                    # at rest the picture has to stay as it was rendered
    P=pic(A.move(X,60/25.)); e=np.abs(P.astype(np.int16)-P0.astype(np.int16)).max(-1); n,lb,s,c=cv2.connectedComponentsWithStats(cv2.dilate((e>12).astype(np.uint8),np.ones((5,5),np.uint8))); r=[]
    for j in range(1,n): m=(lb==j)&(e>12); k=int(np.argmax(np.where(m,e,0))); y,x=divmod(k,W); r.append((int(e[y,x]),int(m.sum()),x,y))
    r.sort(key=lambda v:-v[0]*v[1]**.5); print('at rest: changed points (more than 12 of 255)',int((e>12).sum()),'places',len(r),r[:14],flush=True)
    if out:
        for v,_,x,y in r[:8]: x0,y0=min(max(x-24,0),W-48),min(max(y-18,0),P.shape[0]-36); tiles.append(np.vstack([cv2.resize(V[y0:y0+36,x0:x0+48,::-1],None,fx=5,fy=5,interpolation=cv2.INTER_NEAREST) for V in(P0,P)]))
for f in F:
    P=pic(A.move(X,f/25.)); e=st(P); b=e>np.minimum(al*1.15,255)+12; n,lb,s,c=cv2.connectedComponentsWithStats(cv2.dilate(b.astype(np.uint8),np.ones((5,5),np.uint8))); r=[]
    for j in range(1,n): m=(lb==j)&b; k=int(np.argmax(np.where(m,e,0))); y,x=divmod(k,W); r.append((int(e[y,x]),int(m.sum()),x,y))
    r.sort(reverse=True); tot+=int(b.sum()); print('picture',f,'specks',len(r),'points',int(b.sum()),'strongest (how far out of 255, points, x, y):',r[:int(kv.get('n',14))],flush=True)
    if out:
        for v,_,x,y in r[:8]: x0,y0=min(max(x-24,0),W-48),min(max(y-18,0),P.shape[0]-36); tiles.append(np.vstack([cv2.resize(V[y0:y0+36,x0:x0+48,::-1],None,fx=5,fy=5,interpolation=cv2.INTER_NEAREST) for V in(P0,P)]))
print('all points',tot)
if out and tiles: k=8; tiles+=[np.zeros_like(tiles[0])]*(-len(tiles)%k); cv2.imwrite(out,np.vstack([np.hstack(tiles[i:i+k]) for i in range(0,len(tiles),k)]),[1,92])
