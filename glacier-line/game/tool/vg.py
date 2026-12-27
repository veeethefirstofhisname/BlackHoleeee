"""stands on a road (or anywhere) and looks around: vg.py out.jpg models way:place:turn[:side:height] [fov]      models a+b+c, turn 0 = along the road, 180 = back
or vg.py out.jpg models x,y,z,yaw,pitch [fov]"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import numpy as np
from view import Scene; V='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/valley/'
def stand(w):
    nm,s,turn,*o=w.split(':'); s,turn=float(s),float(turn); r=float(o[0]) if o else 0.; h=float(o[1]) if len(o)>1 else 1.7; pit=float(o[2]) if len(o)>2 else None
    if nm=='rail': q=np.load(V+'rail.npz'); P=np.c_[q['P'],q['z']]; S=q['x']
    else: P=np.load(V+'way_%s.npz'%nm)['P']; S=np.r_[0,np.cumsum(np.hypot(*np.diff(P[:,:2],axis=0).T))]
    f=lambda u:np.array([np.interp(u,S,P[:,i]) for i in(0,1,2)]); a,b=f(s-3),f(s+3); t=(b-a)/np.hypot(*(b-a)[:2]); p=f(s)+np.array([t[1],-t[0],0])*r+[0,0,h]; yaw=np.degrees(np.arctan2(t[0],t[1]))+turn; return p,yaw,(np.degrees(np.arctan(t[2]))*np.cos(np.radians(turn)) if pit is None else pit)
if __name__=='__main__':
    out,ms,w=sys.argv[1:4]; fov=float(sys.argv[4]) if len(sys.argv)>4 else 70.; S=Scene()
    for m in ms.split('+'): S.add(m)
    if ',' in w: q=[float(a) for a in w.split(',')]; p,yaw,pit=np.array(q[:3]),q[3],q[4]
    else: p,yaw,pit=stand(w)
    print('eye',p.round(1),'yaw %.0f pitch %.0f'%(yaw,pit)); f=np.array([np.sin(np.radians(yaw)),np.cos(np.radians(yaw)),0]); S.draw(out,p,yaw,pit,fov,1280,720,sun=(210.,42.),size=140.,centre=p+f*90)
