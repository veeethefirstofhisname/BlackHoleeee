"""finished picture -> files for the page: picture, nearness map, movement map. args: view name(out/<name>.exr and .jpg) id quality [pivot=x]"""
import sys,os,subprocess; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np,cv2,json
from dark import rd,pick
B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/'; view,name,i,q=sys.argv[1:5]; kv=dict(x.split('=') for x in sys.argv[5:]); P=B+'page/img/'; os.makedirs(P,exist_ok=True)
im=cv2.imread(B+f'out/{name}.jpg'); o4=[cv2.IMWRITE_JPEG_PROGRESSIVE,1,cv2.IMWRITE_JPEG_OPTIMIZE,1]
if im.shape[1]>2600: cv2.imwrite(P+i+'-4k.jpg',im,[cv2.IMWRITE_JPEG_QUALITY,int(q),*o4]); im=cv2.resize(im,(1920,1074),interpolation=cv2.INTER_AREA); q=85
cv2.imwrite(P+i+'.jpg',im,[cv2.IMWRITE_JPEG_QUALITY,int(q),*o4]); cv2.imwrite(P+i+'-poster.jpg',cv2.resize(im,(1280,716),interpolation=cv2.INTER_AREA),[cv2.IMWRITE_JPEG_QUALITY,80])
S=rd(B+f'out/{name}.exr'); Z=S[[k for k in S if k.endswith('Depth.Z')][0]]; A=np.clip(S[pick(S,'Combined.A')],0,1); s=Z.shape[1]//1280; Z=np.where(A<.03,1e5,Z); 
if s>1: Z=Z[:716*s,:1280*s].reshape(716,s,1280,s).min((1,3))
z0=float(kv.get('z0',np.percentile(Z,.4))); d=np.clip((z0/np.maximum(Z,z0))**.5,0,1).astype(np.float32); d=cv2.dilate(d,np.ones((3,3),np.uint8)); d=cv2.medianBlur(d,3); d=cv2.GaussianBlur(d,(0,0),.9); cv2.imwrite(P+i+'-near.jpg',(d*255+.5).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,93])
r=subprocess.run([sys.executable,B+'py/flow.py',view,B+f'out/{name}.exr',P+i+'-flow.png'],capture_output=True,text=True); print(r.stdout[-300:],r.stderr[-600:])
g=lambda n:os.path.getsize(P+n); print(json.dumps(dict(id=i,size=g(i+'.jpg')+g(i+'-near.jpg')+g(i+'-flow.png'),z0=round(z0,2),centre=round(float(d[340:380,620:660].mean()),3))),{n:g(n)//1024 for n in(i+'.jpg',i+'-near.jpg',i+'-flow.png',i+'-poster.jpg')})
