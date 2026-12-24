"""a freshly rendered lake for a large finished picture: only where both pictures show water, everything in front of it stays. args: big.exr part.exr x0,y0,x1,y1 out.exr"""
import sys,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np,cv2,OpenEXR
from dark import rd,pick
big,part,fr,out=sys.argv[1:5]; x0,y0,x1,y1=[float(v) for v in fr.split(',')]; cutpx=lambda q,n:int(np.float32(q)*np.float32(n)); two=lambda n:n.split('.')[-2:]
A,Q=rd(big),rd(part); H,W=A[pick(A,'Combined.R')].shape; h,w=Q[pick(Q,'Combined.R')].shape; X,Y=cutpx(x0,W),H-cutpx(1-y1,H)-h; assert abs(w-(x1-x0)*W)<3 and abs(h-(y1-y0)*H)<3,'the part is not as fine as the picture'
sl=np.s_[Y:Y+h,X:X+w]; ix=lambda D:np.round(D[[n for n in D if 'Index' in n][0]])==8; m=(ix(A)[sl]&ix(Q)).astype(np.uint8); print('water in both',int(m.sum()),'only in one',int((ix(A)[sl]!=ix(Q)).sum()))
m[:3]=m[-3:]=0; m[:,:3]=m[:,-3:]=0; m=cv2.GaussianBlur(cv2.erode(m,np.ones((3,3),np.uint8)).astype(np.float32),(0,0),.7)*m
for n in A:
    q=[v for v in Q if two(v)==two(n)]
    if q and 'Combined' in n: a=A[n]=A[n].copy(); a[sl]=a[sl]*(1-m)+Q[q[0]]*m
t=out+'.tmp.exr'; OpenEXR.File({'compression':OpenEXR.ZIP_COMPRESSION,'type':OpenEXR.scanlineimage},{n:np.ascontiguousarray(v.astype(np.float32)) for n,v in A.items()}).write(t); os.replace(t,out); print('written',out)
