"""the eyes of the passengers, rendered again with living eyes (eyes.py), go into the finished layers of a ride: only a soft field round each pair of eyes changes.
args: layer.exr part.exr heads.npz x0,y0,x1,y1 (the part that was rendered, fractions from the top left) [keep=folder for the old one] [front=p00 (names with commas): the forehead and the start of the hair come from the new strip too]"""
import sys,os,shutil,numpy as np,OpenEXR
def rd(p):
    d={}
    for q in OpenEXR.File(p,separate_channels=True).parts: d.update({k:np.asarray(v.pixels,np.float32) for k,v in q.channels.items()})
    return d
a=[q for q in sys.argv[1:] if '=' not in q]; kv=dict(q.split('=') for q in sys.argv[1:] if '=' in q); o,p=a[:2]; h=np.load(a[2]); x0,y0,x1,y1=map(float,a[3].split(',')); S,D=rd(o),rd(p); K=[k for k in S if k in D and any('Combined.'+c in k for c in 'RGB')]; H,W=S[K[0]].shape; assert D[K[0]].shape==(H,W) and len(K)>=3,(D[K[0]].shape,(H,W),K); k=W/1920.
X,Y=(np.arange(W)+.5)/k,(np.arange(H)+.5)/k; R=(x0*1920+1,y0*H/k+1,x1*1920-1,y1*H/k-1); M=np.zeros((H,W),np.float32); n=0; e=[]
for i,b in enumerate(h['box']):
    if f'eye{i}' not in h.files: continue
    b=[float(v) for v in b]
    if b[0]<R[0] or b[1]<R[1] or b[2]>R[2] or b[3]>R[3]: print('outside the part:',i,h['who'][i],b); continue
    s=max(2.5,.22*min(b[2]-b[0],b[3]-b[1])); f=lambda t,u,v:np.clip(np.minimum(t-u,v-t)/s,0,1); m=(f(Y,b[1],b[3])[:,None]*f(X,b[0],b[2])[None]).astype(np.float32); m=m*m*(3-2*m); z=(m>.02)&(m<.5)
    if z.any(): c=[k_ for k_ in K]; e.append(float(np.mean([np.abs(D[c_][z]-S[c_][z]).mean() for c_ in c])/max(np.mean([S[c_][z].mean() for c_ in c]),1e-4)))
    M=np.maximum(M,m); n+=1
for i,w in enumerate(h['who']):                                                          # forehead: a soft ellipse from above the brows to behind the hairline
    if str(w) not in kv.get('front','').split(','): continue
    q=h['px'][i]; E=(q[3]+q[4])/2; mm=float(h['FL'])/E[2]/1000.; v=q[5][:2]-q[0][:2]; v=v/np.linalg.norm(v); c_=E[:2]+v*78*mm; r_=np.hypot(((X[None]-c_[0])*-v[1]+(Y[:,None]-c_[1])*v[0])/(82*mm),((X[None]-c_[0])*v[0]+(Y[:,None]-c_[1])*v[1])/(40*mm)); m=np.clip((1-r_)/.28,0,1).astype(np.float32); m=m*m*(3-2*m); ok=c_[1]-40*mm>R[1] and c_[1]+40*mm<R[3] and c_[0]>R[0]
    z=(m>.02)&(m<.5); print('forehead of',w,'at',c_.round(0),'half width',round(82*mm,1),'inside the part',ok,'difference along its edge',round(float(np.mean([np.abs(D[c][z]-S[c][z]).mean() for c in K])/max(np.mean([S[c][z].mean() for c in K]),1e-4))*100,1),'%')
    if ok: M=np.maximum(M,m)
I=M>.9; print(os.path.basename(o),'eyes of',n,'people; difference along the edges',np.round(np.mean(e)*100,1),'% (largest',np.round(np.max(e)*100,1),'), inside',round(float(np.mean([np.abs(D[c][I]-S[c][I]).mean() for c in K])/max(np.mean([S[c][I].mean() for c in K]),1e-4))*100,1),'%')
if kv.get('keep'): os.makedirs(kv['keep'],exist_ok=True); t=kv['keep']+'/'+os.path.basename(os.path.dirname(o))+'_'+os.path.basename(o); (not os.path.exists(t)) and shutil.copy2(o,t)
for c in K: S[c]=S[c]*(1-M)+D[c]*M
if 'dry' not in kv: OpenEXR.File({'compression':OpenEXR.ZIP_COMPRESSION,'type':OpenEXR.scanlineimage},{c:(v if 'Depth' in c or 'Index' in c else v.astype(np.float16)) for c,v in S.items()}).write(o+'.tmp.exr'); os.replace(o+'.tmp.exr',o)
