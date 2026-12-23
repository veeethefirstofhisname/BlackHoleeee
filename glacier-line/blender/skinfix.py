"""brings skin that came out too orange in a finished picture back to a measured human tone; the brightness stays.
args: picture.exr x0,y0,x1,y1 [x0,y0,x1,y1 ...] in fractions of the picture [out=other.exr]"""
import sys,os,numpy as np,OpenEXR
a=[q for q in sys.argv[1:] if '=' not in q]; kv=dict(q.split('=') for q in sys.argv[1:] if '=' in q); P=a[0]; A={}
for q in OpenEXR.File(P,separate_channels=True).parts: A.update({k:v.pixels for k,v in q.channels.items()})
K=[next(k for k in A if k.endswith('Combined.'+c)) for c in 'RGB']; H,W=A[K[0]].shape
for k in K: A[k]=np.array(A[k])
s=lambda v:np.clip(v,0,1)**2*(3-2*np.clip(v,0,1))
for b in a[1:]:
    x0,y0,x1,y1=[float(v) for v in b.split(',')]; r=np.s_[round(y0*H):round(y1*H),round(x0*W):round(x1*W)]; R,G,B=[A[k][r].astype(np.float32) for k in K]; rg=R/np.maximum(G,1e-4); gb=G/np.maximum(B,1e-4); w=s((rg-1.45)/.35)*s((R-.015)/.02)*s((gb-1.05)/.2)
    rg2=1.74*(np.clip(rg,1.4,4)/2.45)**.35; gb2=1.38*(np.clip(gb,1.,3.5)/1.8)**.35; Y=.2126*R+.7152*G+.0722*B; g=Y/(.2126*rg2+.7152+.0722/gb2); N=(g*rg2,g,g/gb2); print(b,'skin pixels',int((w>.5).sum()),'R/G',round(float(np.median(rg[w>.5])),2),'to',round(float(np.median(rg2[w>.5])),2),'G/B',round(float(np.median(gb[w>.5])),2),'to',round(float(np.median(gb2[w>.5])),2))
    for k,o,n in zip(K,(R,G,B),N): A[k][r]=(o*(1-w)+n*w).astype(A[k].dtype)
o=kv.get('out',P); t=o+'.tmp.exr'; OpenEXR.File({'compression':OpenEXR.ZIP_COMPRESSION,'type':OpenEXR.scanlineimage},A).write(t); os.replace(t,o); print('written',o)
