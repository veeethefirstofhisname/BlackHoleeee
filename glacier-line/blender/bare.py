"""finds bald ground of ochre colour in the pictures of a ride and says where it lies. args: ride tag pictures out.npy"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import ridecut as rc,numpy as np
from dark import *
A=[]; name,tag,gs,out=sys.argv[1:5]; from layout import VIEWS; TH=np.tan(np.radians(VIEWS[name]['fov']/2))
for g in[int(v) for v in gs.split(',')]:
    P=rd(rc.B+f'out/mo/{tag}/w{g:04d}.exr'); Z=P[[k for k in P if k.endswith('Depth.Z') or k.endswith('Depth.V')][0]]; ix=np.round(P[[k for k in P if 'Index' in k][0]]).astype(int); H,W=Z.shape; e,F,R_,U=rc.basis(name,g); FL=W/2/TH; C=np.stack([P[pick(P,f'Combined.{k}')] for k in 'RGB'],-1); yy,xx=np.mgrid[0:H,0:W]
    m=(ix==0)&(Z>250)&(Z<4000)&(C[...,0]>C[...,1]*1.04)&(C[...,0]>C[...,2]*2.6)&(C[...,0]>.03); p=e+(F+R_*((xx[m]+.5-W/2)/FL)[:,None]+U*((H/2-yy[m]-.5)/FL)[:,None])*Z[m][:,None]; A.append(np.c_[p,np.full(len(p),g)]); print(g,'bare pixels',int(m.sum()),flush=True)
A=np.concatenate(A); np.save(rc.B+out,A.astype(np.float32)); q=np.floor(A[:,:2]/100).astype(int); u,n=np.unique(q,axis=0,return_counts=True); o=np.argsort(-n)[:28]
for i in o: s=(q==u[i]).all(1); print('box',u[i]*100,'pixels',n[i],'height',A[s,2].min().round(),A[s,2].max().round(),'in',sorted(set(A[s,3].astype(int))))
