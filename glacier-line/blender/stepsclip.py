"""the jump check on finished videos, with the moment where the video starts over. args: mp4 files"""
import sys,cv2,numpy as np
cv2.setNumThreads(1)
for p in sys.argv[1:]:
    v=cv2.VideoCapture(p); Q=[]
    while True:
        ok,q=v.read()
        if not ok: break
        Q.append(cv2.resize(cv2.cvtColor(q,cv2.COLOR_BGR2GRAY),(480,268),interpolation=cv2.INTER_AREA).astype(np.int16))
    n=len(Q); R=[]
    for k in range(n):
        d=np.abs(Q[k]-Q[k-1]); h,w=d.shape; R.append([d.mean()]+[d[h*i//4:h*(i+1)//4,w*j//4:w*(j+1)//4].mean() for i in range(4) for j in range(4)])
    R=np.array(R); O=[]
    for k in range(n):
        e=R[k]/(np.maximum(R[k-1],R[(k+1)%n])+.15)
        if e.max()>1.6: O.append((k,round(float(e[0]),2),round(float(e[1:].max()),2),'field',int(e[1:].argmax())))
    print(p.split('/')[-1],n,'pictures, usual step',np.median(R[:,0]).round(2),'largest',R[:,0].max().round(2),'at',int(R[:,0].argmax()),', start over',R[0,0].round(2),'| jumps:',O[:12],len(O),flush=True)
