"""a part of a large layer that was rendered again goes into the finished layer, with a soft edge.
args: layer.exr part.exr x0,y0,x1,y1 (fractions from the top left, as given to the render) [soft=40] [keep=folder for the old one]"""
import sys,os,shutil,numpy as np,OpenEXR
def rd(p):
    d={}
    for q in OpenEXR.File(p,separate_channels=True).parts: d.update({k:np.asarray(v.pixels,np.float32) for k,v in q.channels.items()})
    return d
a=[q for q in sys.argv[1:] if '=' not in q]; kv=dict(q.split('=') for q in sys.argv[1:] if '=' in q); o,p=a[:2]; x0,y0,x1,y1=map(float,a[2].split(',')); soft=float(kv.get('soft',40)); S=rd(o); D=rd(p); K=[k for k in S if k in D and any(s in k for s in('Combined.','Depth','Mist','Index'))]; H,W=S[K[0]].shape; assert D[K[0]].shape==(H,W),'other size'
def cut(q,n): return int(np.float32(q)*np.float32(n))
c0,c1=cut(x0,W),cut(x1,W); r0,r1=H-cut(1-y0,H),H-cut(1-y1,H); X,Y=np.arange(W)+.5,np.arange(H)+.5
def ramp(t,a,b,A,B):          # no soft edge where the part reaches the edge of the picture
    m=np.ones_like(t); m=np.minimum(m,(t-a)/soft) if a>A else m; m=np.minimum(m,(b-t)/soft) if b<B else m; m=np.where((t>a)&(t<b),np.clip(m,0,1),0); return m*m*(3-2*m)
M=(ramp(Y,r0,r1,0,H)[:,None]*ramp(X,c0,c1,0,W)[None]).astype(np.float32); I=M>=.5
if kv.get('keep'): os.makedirs(kv['keep'],exist_ok=True); t=kv['keep']+'/'+os.path.basename(os.path.dirname(o))+'_'+os.path.basename(o); (not os.path.exists(t)) and shutil.copy2(o,t)
z=(M>0)&(M<1); e=[float(np.abs(D[k][z]-S[k][z]).mean()) for k in K if 'Combined.' in k][:3]; q=[float(np.abs(S[k][z]).mean()) for k in K if 'Combined.' in k][:3]; print('difference along the soft edge',np.round(e,4),'of',np.round(q,4),'inside changed',round(float(np.mean([np.abs(D[k][M>=1]-S[k][M>=1]).mean() for k in K if 'Combined.' in k][:3])),4))
for k in K: S[k]=S[k]*(1-M)+D[k]*M if 'Combined' in k or 'Mist' in k else np.where(I,D[k],S[k])
OpenEXR.File({'compression':OpenEXR.ZIP_COMPRESSION,'type':OpenEXR.scanlineimage},{k:(v if 'Depth' in k or 'Index' in k else v.astype(np.float16)) for k,v in S.items()}).write(o+'.tmp.exr'); os.replace(o+'.tmp.exr',o); print('pasted',p,'into',o,'columns',c0,c1,'rows',r0,r1)
