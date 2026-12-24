"""the outlines of the heads carry a little grain from the renderer: loose hairs become rows of dots. The same cleaner that calms the pictures calms them. args: folder in out/mo; the first version stays as heads_raw.npz"""
import sys,os,shutil; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__))); os.environ['OIDN_T']='1'
import numpy as np,cv2,oidn
B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/out/mo/'+sys.argv[1]+'/'; raw=B+'heads_raw.npz'
if not os.path.exists(raw): shutil.copy2(B+'heads.npz',raw)
q=np.load(raw); D={k:q[k] for k in q.files}; T=[]
for k in sorted(D):
    if k.startswith('out') and k[3:].isdigit():
        A=D[k].astype(np.float32)/65535.; P=cv2.copyMakeBorder(A,24,24,24,24,cv2.BORDER_REPLICATE); O=np.clip(oidn.clean(P),0,1)[24:-24,24:-24]; O=np.where(A>=.9995,np.maximum(O,.985),O); O=np.where((A<=0)&(O<.004),0,O); print(k,D['who'][int(k[3:])],A.shape,'mean change',round(float(np.abs(O-A).mean()),5),'largest',round(float(np.abs(O-A).max()),3)); D[k]=(O*65535+.5).astype(np.uint16)
        if len(T)<4: y,x=np.unravel_index(np.argmax(cv2.blur(((A>.02)&(A<.6)).astype(np.float32),(61,61))[:max(A.shape[0]//2,62)]),A.shape); y,x=min(max(y-45,0),A.shape[0]-90),min(max(x-45,0),A.shape[1]-90); T.append(np.vstack([cv2.resize((M[y:y+90,x:x+90]*255).astype(np.uint8),None,fx=5,fy=5,interpolation=cv2.INTER_NEAREST) for M in(A,O)]))
np.savez_compressed(B+'heads_new.npz',**D); os.replace(B+'heads_new.npz',B+'heads.npz'); cv2.imwrite(__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/out/hd/outclean_'+sys.argv[1]+'.jpg',np.hstack(T),[1,92])
