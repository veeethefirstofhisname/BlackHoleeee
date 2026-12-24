"""the finished large picture of the bridge with the same falling water as in the moving scene: where the old water stood the dry rock goes in, then one picture of the falling water is laid over it.
args: big.exr tag picture x0,y0,x1,y1 out.exr [reach=11 (picture points round the old water) show=x.jpg]"""
import sys,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np,cv2,OpenEXR
from dark import rd,pick
B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/'; big,tag,k,fr,out=sys.argv[1:6]; kv=dict(q.split('=') for q in sys.argv[6:]); x0,y0,x1,y1=[float(v) for v in fr.split(',')]; D=B+f'out/mo/{tag}/'; cutpx=lambda q,n:int(np.float32(q)*np.float32(n)); two=lambda n:n.split('.')[-2:]
A,Q,L=rd(big),rd(D+'plate_part.exr'),rd(D+f'{int(k):04d}.exr'); b=np.load(D+f'{int(k):04d}.npy'); H,W=A[pick(A,'Combined.R')].shape; h,w=Q[pick(Q,'Combined.R')].shape; X,Y=cutpx(x0,W),H-cutpx(1-y1,H)-h; sl=np.s_[Y:Y+h,X:X+w]; rgb=lambda d,s=np.s_[:]:np.stack([d[pick(d,'Combined.'+c)][s] for c in 'RGB'],-1)
assert abs(w-(x1-x0)*W)<3 and abs(h-(y1-y0)*H)<3,('the part is not as fine as the picture',w,h,W,H)
la,lq=np.log1p(np.clip(rgb(A,sl),0,60)*3),np.log1p(np.clip(rgb(Q),0,60)*3); best=min((float(np.median(np.abs(np.roll(lq,(dy,dx),(0,1))[4:-4:3,4:-4:3]-la[4:-4:3,4:-4:3]))),dy,dx) for dy in(-1,0,1) for dx in(-1,0,1)); print('best fit (difference, down, right)',best); assert best[1:]==(0,0),'the part does not sit where it should'
ix=np.round(A[[n for n in A if 'Index' in n][0]][sl]); wet=(ix==7).astype(np.uint8); r=int(kv.get('reach',11)); E=lambda n:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*n+1,2*n+1))
d=cv2.GaussianBlur((la-lq).max(-1),(0,0),1.); wet|=((d>.10)&(cv2.dilate(wet,E(34))>0)).astype(np.uint8)                   # fine drops that the pass for the kind of thing does not know: brighter than the dry rock and close to the water
wet=cv2.morphologyEx(wet,cv2.MORPH_CLOSE,E(9)); m=cv2.GaussianBlur(cv2.dilate(wet,E(r)).astype(np.float32),(0,0),r*.45); edge=np.minimum.reduce([*(lambda yy,xx:(xx,w-1-xx,yy,h-1-yy))(*np.mgrid[0:h,0:w])]); m*=np.clip((edge-3)/24.,0,1); print('share of the piece that is renewed',round(float(m.mean()),3))
O={n:v.copy() for n,v in A.items()}
for n in O:
    q=[v for v in Q if two(v)==two(n)]
    if q: a,c=O[n][sl],Q[q[0]]; O[n][sl]=np.where(m>.5,c,a) if('Depth' in n or 'Index' in n) else a*(1-m)+c*m
a=np.clip(L[pick(L,'Combined.A')],0,1); hh,ww=a.shape; xa,ya=cutpx(b[0],W),H-cutpx(b[1],H)-hh; s2=np.s_[ya:ya+hh,xa:xa+ww]
for c in 'RGB': n=pick(O,'Combined.'+c); O[n][s2]=O[n][s2]*(1-a)+np.maximum(L[pick(L,'Combined.'+c)],0)
t=out+'.tmp.exr'; OpenEXR.File({'compression':OpenEXR.ZIP_COMPRESSION,'type':OpenEXR.scanlineimage},{n:np.ascontiguousarray(v.astype(np.float32)) for n,v in O.items()}).write(t); os.replace(t,out); print('written',out)
if 'show' in kv: T=lambda x:(np.clip((x*2.2/(x*2.2+.55)*1.35),0,1)**.5*255)[...,::-1]; cv2.imwrite(kv['show'],np.hstack([T(rgb(A,sl)),T(rgb(O,sl))]).clip(0,255).astype(np.uint8),[1,93])
