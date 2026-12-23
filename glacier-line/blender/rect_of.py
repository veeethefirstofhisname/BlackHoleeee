"""picture rectangle of boxes in the scene for a view. args: view x0,x1,y0,y1,z0,z1 [...] -> x0,y0,x1,y1 from the top left"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np; from layout import VIEWS
def rect(view,box,asp=1280/716):
    V=VIEWS[view]; y,p=np.radians(V['yaw']),np.radians(V['pitch']); F=np.array([np.sin(y)*np.cos(p),np.cos(y)*np.cos(p),np.sin(p)]); R=np.array([np.cos(y),-np.sin(y),0.]); U=np.cross(R,F); FL=.5/np.tan(np.radians(V['fov']/2)); a=[np.linspace(box[2*i],box[2*i+1],5) for i in range(3)]; P=np.stack(np.meshgrid(*a),-1).reshape(-1,3)-V['eye']; z=P@F; k=z>.3; u,v=.5+P[k]@R/z[k]*FL,.5-P[k]@U/z[k]*FL*asp; return max(0,u.min()),max(0,v.min()),min(1,u.max()),min(1,v.max())
if __name__=='__main__':
    for q in sys.argv[2:]: print(q,'->',','.join(f'{v:.3f}' for v in rect(sys.argv[1],[float(t) for t in q.split(',')])))
