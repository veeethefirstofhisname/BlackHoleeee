"""puts the strips of a large picture together. args: out/name.exr strips"""
import sys,numpy as np,OpenEXR,os
p,n=sys.argv[1],int(sys.argv[2]); P=[]
for i in range(n):
    f=OpenEXR.File(p[:-4]+f'_s{i}.exr',separate_channels=True); d={}
    for q in f.parts: d.update({k:v.pixels for k,v in q.channels.items()})
    P.append(d)
K=list(P[0]); hs=[d[K[0]].shape[0] for d in P]; w=P[0][K[0]].shape[1]; ov=32 if len(sys.argv)<4 else int(sys.argv[3]); H=sum(hs)-2*ov*(n-1); o={k:np.zeros((H,w),np.float32) for k in K}; W=np.zeros((H,1),np.float32)
for i,d in enumerate(P):
    a=H*i//n-(ov if i else 0); h=hs[i]; r=np.minimum((np.arange(h)+.5)/(2*ov) if i else np.full(h,1.),(h-np.arange(h)-.5)/(2*ov) if i<n-1 else np.full(h,1.)).clip(0,1).astype(np.float32)[:,None]
    for k in K:
        if 'Combined' in k or 'Mist' in k: o[k][a:a+h]+=d[k]*r
        else: o[k][a:a+h]=np.where(r>=.5,d[k],o[k][a:a+h])
    W[a:a+h]+=r
print('joined',H,w,'weights',float(W.min().round(3)),float(W.max().round(3))); OpenEXR.File({'compression':OpenEXR.ZIP_COMPRESSION,'type':OpenEXR.scanlineimage},o).write(p); [os.remove(p[:-4]+f'_s{i}.exr') for i in range(n)]
