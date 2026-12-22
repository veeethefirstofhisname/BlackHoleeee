"""puts a re-rendered part into the finished large picture; the join runs where old and new look the same.
args: big.exr part.exr x0,y0,x1,y1 (fractions, as given to the render) [band=220 out=big.exr show=x.jpg]"""
import sys,numpy as np,OpenEXR,os,cv2
B,P=sys.argv[1:3]; fr=[float(v) for v in sys.argv[3].split(',')]; kv=dict(q.split('=') for q in sys.argv[4:]); bw=int(kv.get('band',220))
def rd(p):
    d={}
    for q in OpenEXR.File(p,separate_channels=True).parts: d.update({k:v.pixels for k,v in q.channels.items()})
    return d
A,C=rd(B),rd(P); K=[k for k in A if k in C]; H,W=A[K[0]].shape; h,w=C[K[0]].shape; x0,y0=round(fr[0]*W),H-round((1-fr[1])*H); print('big',(W,H),'part',(w,h),'channels',len(K),'of',len(A)); L=lambda d:np.stack([np.log1p(np.clip(np.asarray(d[[k for k in d if k.endswith('Combined.'+c)][0]],np.float32),0,60)*3) for c in 'RGB'],-1)
la,lc=L(A),L(C); best=None
for dy in range(-2,3):
    for dx in range(-2,3):
        a,b=y0+dy,x0+dx
        if a<0 or b<0 or a+h>H or b+w>W: continue
        e=float(np.median(np.abs(la[a:a+h:3,b:b+w:3]-lc[::3,::3]))); best=min(best,(e,a,b)) if best else (e,a,b)
e,a,b=best; print('placed at',(b,a),'expected',(x0,y0),'median difference',round(e,4))
D=cv2.GaussianBlur(np.abs(la[a:a+h,b:b+w]-lc).max(-1),(0,0),1.6)**1.3+.004; m=np.ones((h,w),np.float32)
def cut(E):
    """cheapest path down the band E (rows x band); returns the band column for every row"""
    n,k=E.shape; c=E.copy(); 
    for i in range(1,n): q=c[i-1]; c[i]+=np.minimum(np.minimum(q,np.r_[1e9,q[:-1]]),np.r_[q[1:],1e9])
    p=np.empty(n,int); p[-1]=c[-1].argmin()
    for i in range(n-2,-1,-1): j=p[i+1]; l,r=max(j-1,0),min(j+2,k); p[i]=l+c[i,l:r].argmin()
    return p,float(np.take_along_axis(E,p[:,None],1).mean())
bx,by=min(bw,w//3),min(bw,h//3); X=np.arange(bx)[None]; Y=np.arange(by)[None]
if b+w<W: p,c=cut(D[:,-bx:]); m[:,-bx:]*=(X<p[:,None]); print('right join',round(c,4))
if b>0: p,c=cut(D[:,:bx][:,::-1]); m[:,:bx]*=(X<p[:,None])[:,::-1]; print('left join',round(c,4))
if a+h<H: p,c=cut(D[-by:].T); m[-by:]*=(Y<p[:,None]).T; print('lower join',round(c,4))
if a>0: p,c=cut(D[:by][::-1].T); m[:by]*=(Y<p[:,None]).T[::-1]; print('upper join',round(c,4))
print('whole part',round(float(D.mean()),4)); r=cv2.GaussianBlur(m,(0,0),2.2)
if 'show' in kv: q=np.clip(la[a:a+h,b:b+w]*(1-r[...,None])+lc*r[...,None],0,3)/3; e_=cv2.dilate(m.astype(np.uint8),np.ones((3,3)))-m.astype(np.uint8); q[e_>0]=(1,0,0); cv2.imwrite(kv['show'],(q[...,::-1]*255).astype(np.uint8))
if kv.get('dry')!='1':
    for k in K:
        A[k]=np.array(A[k]); ty=A[k].dtype; q=A[k][a:a+h,b:b+w].astype(np.float32); v=np.asarray(C[k],np.float32); A[k][a:a+h,b:b+w]=(q*(1-r)+v*r if('Combined' in k or 'Mist' in k) else np.where(m>.5,v,q)).astype(ty)
    o=kv.get('out',B); t=o+'.tmp.exr'; OpenEXR.File({'compression':OpenEXR.ZIP_COMPRESSION,'type':OpenEXR.scanlineimage},A).write(t); os.replace(t,o); print('pasted into',o)
