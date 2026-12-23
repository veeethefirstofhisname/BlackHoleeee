"""which part of a ride picture the land can ever be seen in: black where panes let something through (with a margin for the rocking and for people who lean), white where the own coach hides it all. args: tag [margin in pixels at 1920] [land=tag name=view run=2.5]
land, run: a finished small world picture of the same ride tells how far away the land is; then everything that runs into view within that many pictures is rendered too"""
import sys,glob; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from dark import *; import cv2,numpy as np
D=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/out/mo/'+sys.argv[1]+'/'; kv=dict(x.split('=') for x in sys.argv[2:] if '=' in x); n_=[x for x in sys.argv[2:] if '=' not in x]; m=int(n_[0]) if n_ else 22; P=rd(sorted(glob.glob(D+'t[0-9]*.exr'))[0]); T=np.stack([P[pick(P,f'Combined.{c}')] for c in 'RGB'],-1).max(-1); H,W=T.shape; r=max(2,round(m*W/1920)); o=cv2.morphologyEx((T>.004).astype(np.uint8),cv2.MORPH_OPEN,np.ones((2,2),np.uint8)); see=cv2.dilate(o,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)))
if 'land' in kv:
    from ridecut import Ride,basis,FAR; import os; from layout import RIDES
    q=kv['land']; s=Ride(kv['name'],q); st=RIDES[kv['name']]['still']; g=min(s.keys,key=lambda k:abs(k-st)); Q=s.key(g); Z=Q['Z'].copy(); on=cv2.resize(o,(s.W,s.H),interpolation=cv2.INTER_AREA)>0; Z[(Z<=0)|(Z>=FAR)]=0; Z[~on]=0; y_,x_=np.nonzero(Z>0); z=Z[y_,x_][:,None]; e,F,R_,U=basis(s.name,g); X=e+(F+R_*((x_+.5-s.W/2)/s.FL)[:,None]+U*((s.H/2-y_-.5)/s.FL)[:,None])*z; b=np.zeros((s.H,s.W),np.uint8); n=float(kv.get('run',2.5))
    for t in np.linspace(-n,n,41):
        e,F,R_,U=basis(s.name,g+t); w=(X-e)@F; k=w>.3; u=(s.W/2+s.FL*((X-e)@R_)[k]/w[k]).astype(int); v=(s.H/2-s.FL*((X-e)@U)[k]/w[k]).astype(int); i=(u>=0)&(u<s.W)&(v>=0)&(v<s.H); b[v[i],u[i]]=1
    b=cv2.morphologyEx(b,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8)); see=np.maximum(see,cv2.resize(cv2.dilate(b,np.ones((3,3),np.uint8)),(W,H),interpolation=cv2.INTER_NEAREST))
cv2.imwrite(D+'mask.png',(255*(1-see)).astype(np.uint8)); print(W,H,'land visible in',round(100*float((T>.004).mean()),1),'% of the picture, rendered',round(100*float(see.mean()),1),'%')
