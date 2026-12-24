"""the sky of a large still, moved to where its clouds stand in one picture of the moving scene, so that both show the same moment. args: sky.exr clip picture out.exr"""
import sys,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np,cv2,OpenEXR
from cut import CLIPS,FPS; from dark import rd
a,clip,f,out=sys.argv[1:5]; Q=rd(a); T=CLIPS[clip]['n']/FPS; t=int(f)/FPS; g=1.02
for n,v in Q.items(): H,W=v.shape; o=-1.4*W/1280.*(t-T/2); Q[n]=cv2.warpAffine(v.astype(np.float32),np.float32([[g,0,(1-g)*W/2+o],[0,g,(1-g)*H/2]]),(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
w=out+'.tmp.exr'; OpenEXR.File({'compression':OpenEXR.ZIP_COMPRESSION,'type':OpenEXR.scanlineimage},{n:np.ascontiguousarray(v) for n,v in Q.items()}).write(w); os.replace(w,out); print('clouds moved by',round(o,1),'of',W,'->',out)
