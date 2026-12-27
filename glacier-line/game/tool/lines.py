"""railway and roads as files for the rules of the game (core/gl_line.h): points one metre apart on a smooth curve, bends, tunnels, bridges.
lines.py        game/data/rail.line, road_<name>.line"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); from ground import *; import os,struct; from scipy.interpolate import CubicSpline; from scipy.ndimage import uniform_filter1d
OUT=__file__.rsplit('/',2)[0]+'/data/'
def write(name,x0,P,k,fl): open(OUT+name+'.line','wb').write(b'GLN1'+struct.pack('<Idd',len(P),x0,1.)+P.astype('<f8').tobytes()+k.astype('<f4').tobytes()+fl.astype(np.uint8).tobytes()); print(name,len(P),'m from',round(x0,1),'height',P[:,2].min().round(1),P[:,2].max().round(1),'smallest radius',round(1/np.abs(k).max(),1),'steepest %.1f %%'%(100*np.abs(np.gradient(P[:,2])).max()),os.path.getsize(OUT+name+'.line'),'bytes')
def smooth(x,P,lift=0.):
    """uniform metres on a cubic curve through the points"""
    s=CubicSpline(x,P,axis=0); u=np.arange(np.ceil(x[0]),np.floor(x[-1])+1e-6,1.); Q=s(u); Q[:,2]+=lift; d=s(u,1); h=np.unwrap(np.arctan2(d[:,1],d[:,0])); return u,Q,uniform_filter1d(np.gradient(h,u),9,mode='nearest')
if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True); N=Net(base2()); l=N.rail; u,Q,k=smooth(l.x,l.P,.80); w=lambda I,p=0:np.any([(u>=a-p)&(u<=b+p) for a,b in I],0); write('rail',u[0],Q,k,w(TUNNEL)*1+w(BRIDGE,1)*2)
    for n,l in N.ways.items():
        if l.kind=='path': continue
        u,Q,k=smooth(l.s,l.P); b=np.interp(u,l.s,l.bridge.astype(float))>.5 if hasattr(l,'bridge') else np.zeros(len(u),bool); write('road_'+n,0.,Q,k,b*2)
