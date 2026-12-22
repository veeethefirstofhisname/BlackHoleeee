"""smaller copies of texture files that are far finer than any picture shows: assets/small + map.json (old path -> new path)"""
import os,glob,json,hashlib,numpy as np,cv2,OpenEXR
from concurrent.futures import ThreadPoolExecutor
B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/'; O=B+'assets/small/'; os.makedirs(O,exist_ok=True); D=B+'bcfg/extensions/.user/user_default/mpfb/data/'
L=[(p,1024) for p in glob.glob(B+'assets/models/*/textures/*') if p.endswith('.exr')]+[(p,2048) for p in glob.glob(D+'clothes/*/*.png')+glob.glob(D+'hair/*/*.png')]
L+=[(p,2047.5) for p in glob.glob(B+'assets/models/*/textures/*.png') if any(k in p for k in('alpha','mask','opacity','transluc')) and cv2.imread(p,cv2.IMREAD_UNCHANGED).dtype==np.uint16]      # 16 bits are wasted on a leaf outline
def one(q):
    p,mx=q; o=O+os.path.basename(p).rsplit('.',1)[0]+'_'+hashlib.md5(p.encode()).hexdigest()[:6]+'.png'
    if p.endswith('.exr'):
        f=OpenEXR.File(p); c=f.channels(); k=list(c); a=c[k[0]].pixels.astype(np.float32); a=a[...,:3] if a.ndim==3 else a
        if a.ndim==2 and {'R','G','B'}<=set(k): a=np.stack([c[z].pixels.astype(np.float32) for z in 'RGB'],-1)
        s=mx/max(a.shape[:2]); a=cv2.resize(a,None,fx=s,fy=s,interpolation=cv2.INTER_AREA) if s<1 else a; a=(np.clip(a,0,1)*255+.5).astype(np.uint8); cv2.imwrite(o,a[...,::-1] if a.ndim==3 else a); return p,o
    a=cv2.imread(p,cv2.IMREAD_UNCHANGED)
    if a is None or max(a.shape[:2])<=mx: return None
    s=min(round(mx)/max(a.shape[:2]),1.); a=(a/257).astype(np.uint8) if a.dtype==np.uint16 else a; cv2.imwrite(o,cv2.resize(a,None,fx=s,fy=s,interpolation=cv2.INTER_AREA)); return p,o
with ThreadPoolExecutor(3) as ex: M=dict(r for r in ex.map(one,L) if r)
json.dump(M,open(O+'map.json','w')); print('files',len(M),'of',len(L))
