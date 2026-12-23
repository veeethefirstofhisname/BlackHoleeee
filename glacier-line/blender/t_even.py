"""does every picture fit between its neighbours? looks for spots that differ from the mean of the pictures before and after much more than the pictures round it do. args: folder first last [n]"""
import sys,cv2,numpy as np,os
B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/out/cut/'+sys.argv[1]+'/'; a,b=int(sys.argv[2]),int(sys.argv[3]); n=int(sys.argv[4]) if len(sys.argv)>4 else 12; cv2.setNumThreads(2); P={}
def g(f):
    if f not in P: q=cv2.imread(B+f'{f:04d}.jpg'); P[f]=None if q is None else cv2.cvtColor(q,cv2.COLOR_BGR2GRAY).astype(np.float32)
    return P[f]
R=[]; prev={}
for f in range(a+1,b-1):
    x,y,z=g(f-1),g(f),g(f+1); P.pop(f-2,None)
    if x is None or y is None or z is None: continue
    d=cv2.resize(np.abs(y-(x+z)/2),(120,67),interpolation=cv2.INTER_AREA); prev[f]=d
for f in prev:
    q=[prev[k] for k in(f-2,f-1,f+1,f+2) if k in prev]
    if len(q)<3: continue
    e=prev[f]-1.6*np.max(q,0)-2.; j=np.unravel_index(e.argmax(),e.shape); R.append((float(e.max()),f,int(j[1]*16),int(j[0]*16),float(prev[f].mean())))
R.sort(reverse=True); print('mean change',round(float(np.mean([r[4] for r in R])),2)); [print('picture',f,'at',x,y,'by',round(e,1)) for e,f,x,y,_ in R[:n]]
ev=np.mean([prev[f].mean() for f in prev if f%2==0]); od=np.mean([prev[f].mean() for f in prev if f%2]); print('even',round(float(ev),3),'odd',round(float(od),3))
