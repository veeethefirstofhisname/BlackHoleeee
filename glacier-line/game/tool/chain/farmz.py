import sys; sys.path.insert(0,'/tmp/claude-0/s/952884577171/scratchpad/b3d/py'); import village as VV, numpy as np
old=VV.stand(VV.ALPH)
sys.path.insert(0,'/home/user/BlackHoleeee/glacier-line/game/tool'); 
import importlib.util as u; s=u.spec_from_file_location('rd','/home/user/BlackHoleeee/glacier-line/game/tool/roads.py'); m=u.module_from_spec(s); s.loader.exec_module(m); Hh=m.height()
new=VV.stand(VV.ALPH,lambda X,Y:Hh(X,Y))
q=np.load('/tmp/claude-0/s/952884577171/scratchpad/b3d/geo/near.npz')['v']; X0,Y0=q[0,0,0],q[0,0,1]; st=.6
for a,b in zip(old,new):
    t,x,y,z,r=a; w,d=VV.SIZE[t]; P=np.array([(i*w/2,j*d/2) for i in(-1,0,1) for j in(-1,0,1)]); c,s_=np.cos(r),np.sin(r); Q=np.c_[x+P[:,0]*c-P[:,1]*s_,y+P[:,0]*s_+P[:,1]*c]; zn=[q[int((b_-Y0)/st),int((a_-X0)/st),2] for a_,b_ in Q]
    print(t,x,y,'old',round(z,2),'near',np.round(zn,1).tolist(),'tiles',np.round(Hh(Q[:,0],Q[:,1]),1).tolist(),'new',round(b[3],2))
