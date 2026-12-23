"""joins the strips of a large layer that was rendered in parts (they overlap a little, there one fades into the other).
args: out.exr part.exr y0 y1 [part.exr y0 y1 ...]   y as fractions from the top, as given to the render"""
import sys,os,numpy as np,OpenEXR
o=sys.argv[1]; a=sys.argv[2:]; P=[(a[i],float(a[i+1]),float(a[i+2])) for i in range(0,len(a),3)]; S=None
def rd(p):
    d={}
    for q in OpenEXR.File(p,separate_channels=True).parts: d.update({k:np.asarray(v.pixels,np.float32) for k,v in q.channels.items()})
    return d
for p,y0,y1 in P:
    D=rd(p); K=[k for k in D if any(s in k for s in('Combined.','Depth','Mist','Index'))]; h,w=D[K[0]].shape
    if S is None:
        H=round(w*716/1280) if h!=round(w*716/1280) else h; S={k:np.zeros((H,w),np.float32) for k in K}; N=np.zeros((H,1),np.float32); B=np.zeros((H,1),np.float32)
    t=(np.arange(H)+.5)/H; f=12/H; m=np.clip((t-y0)/f if y0>0 else 1.,0,1)*np.clip((y1-t)/f if y1<1 else 1.,0,1); m=np.where((t>y0)&(t<y1),np.maximum(m,1e-3),0).astype(np.float32)[:,None]
    if h!=H: q=round(y0*H); D={k:np.pad(D[k],((q,H-q-h),(0,0))) for k in K}
    for k in K:
        if 'Combined' in k or 'Mist' in k: S[k]+=D[k]*m
        else: S[k]=np.where(m>B,D[k],S[k])
    N+=m; B=np.maximum(B,m); print(p,h,w,'rows',int((m>0).sum()),flush=True)
assert N.min()>0,'a gap between the strips'
for k in S:
    if 'Combined' in k or 'Mist' in k: S[k]/=N
OpenEXR.File({'compression':OpenEXR.ZIP_COMPRESSION,'type':OpenEXR.scanlineimage},{k:(v if 'Depth' in k or 'Index' in k else v.astype(np.float16)) for k,v in S.items()}).write(o+'.tmp.exr'); os.replace(o+'.tmp.exr',o); print('joined',o,S[K[0]].shape)
