"""is there a moment at which the whole picture jumps? the mean change from picture to picture, against the steps before and after. args: folder in out/cut, first, last [threads]. Pictures 900-999 are the moments before the start"""
import sys,cv2,numpy as np
B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/out/cut/'+sys.argv[1]+'/'; a,b=int(sys.argv[2]),int(sys.argv[3]); cv2.setNumThreads(1); last=None; R=[]; F=[]
for f in range(a,b):
    q=cv2.imread(B+f'{f+1000 if f<0 else f:04d}.jpg',cv2.IMREAD_REDUCED_GRAYSCALE_4)
    if q is None: last=None; continue
    q=q.astype(np.int16)
    if last is not None:
        d=np.abs(q-last); h,w=d.shape; R.append([d.mean()]+[d[h*i//4:h*(i+1)//4,w*j//4:w*(j+1)//4].mean() for i in range(4) for j in range(4)]); F.append(f)
    last=q
R=np.array(R); F=np.array(F); O=[]
for k in range(1,len(R)-1):
    if F[k-1]+1!=F[k] or F[k+1]-1!=F[k]: continue
    m=np.maximum(R[k-1],R[k+1]); e=R[k]/(m+.12)
    if e.max()>1.6: O.append((int(F[k]),round(float(e[0]),2),round(float(e[1:].max()),2),'field',int(e[1:].argmax())))
print(sys.argv[1],a,b,'usual step',np.median(R[:,0]).round(2),'largest',R[:,0].max().round(2),'at',F[R[:,0].argmax()],'| jumps (picture, whole, strongest of 16 fields):',O[:14],len(O))
