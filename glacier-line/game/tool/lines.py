"""railway and roads as files for the rules of the game (core/gl_line.h): points one metre apart on a smooth curve, bends, tunnels, bridges.
lines.py        game/data/rail.line, road_<name>.line, path_<name>.line, lane_<name>.line (streets of the village)
lines.py mine   only siding.line (the railway as it runs when the hidden points lead into the siding: the same metres as rail.line), path_gallery.line (floor of the gallery behind the waterfall)
                and path_ledge.line (the boards along the cliff that lead there)"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); from ground import *; import os,struct; from scipy.interpolate import CubicSpline; from scipy.ndimage import uniform_filter1d
OUT=__file__.rsplit('/',2)[0]+'/data/'
def write(name,x0,P,k,fl): open(OUT+name+'.line','wb').write(b'GLN1'+struct.pack('<Idd',len(P),x0,1.)+P.astype('<f8').tobytes()+k.astype('<f4').tobytes()+fl.astype(np.uint8).tobytes()); print(name,len(P),'m from',round(x0,1),'height',P[:,2].min().round(1),P[:,2].max().round(1),'smallest radius',round(1/np.abs(k).max(),1),'steepest %.1f %%'%(100*np.abs(np.gradient(P[:,2])).max()),os.path.getsize(OUT+name+'.line'),'bytes')
def read(name):
    """(metres, points) of a line of data/"""
    b=open(OUT+name+'.line','rb').read(); assert b[:4]==b'GLN1'; n,x0,st=struct.unpack_from('<Idd',b,4); return x0+st*np.arange(n),np.frombuffer(b,'<f8',3*n,24).reshape(-1,3)
def smooth(x,P,lift=0.):
    """uniform metres on a cubic curve through the points"""
    s=CubicSpline(x,P,axis=0); u=np.arange(np.ceil(x[0]),np.floor(x[-1])+1e-6,1.); Q=s(u); Q[:,2]+=lift; d=s(u,1); h=np.unwrap(np.arctan2(d[:,1],d[:,0])); return u,Q,uniform_filter1d(np.gradient(h,u),9,mode='nearest')
POINTS,SIDE,RADIUS,END=254.,7.,85.,344.                                              # metre of the points, metres to the left of the main line, radius of both bends, last metre
GALLERY=[(56.2,122.3,262.),(58.6,122.6,262.),(66,126,261.7),(78,140,261.),(98,163,259.9),(118,186,259.),(138,209,258.6),(152,232,258.7),(160,262,260.),(165,292,261.9),(171,322,264.),(180,352,266.4),(189,376,268.8),(197.2,391.2,270.3)]
LEDGE=[(38,186,240.),(42.5,174,245.),(46.5,162,250.5),(47.8,152,254.),(49.3,142,257.),(50.6,134,259.3),(52.2,127,261.3),(54.2,123.4,262.),(56.2,122.3,262.)]
def aside(u):
    """metres to the left of the main line: two arcs"""
    T=2*np.sqrt(SIDE*RADIUS); t=np.clip((np.asarray(u,float)-POINTS)/T,0,1); return SIDE*np.where(t<.5,2*t*t,1-2*(1-t)**2)
def mine(l):
    u=np.arange(np.ceil(l.x[0]),END+1e-6,1.); s=CubicSpline(l.x,l.P,axis=0); P=s(u); d=s(u,1); h=np.hypot(d[:,0],d[:,1]); P[:,:2]+=np.c_[-d[:,1],d[:,0]]/h[:,None]*aside(u)[:,None]; P[:,2]+=.80; q=np.gradient(P[:,:2],axis=0); a=np.unwrap(np.arctan2(q[:,1],q[:,0])); k=uniform_filter1d(np.gradient(a)/np.hypot(*q.T),7,mode='nearest'); w=lambda I,p=0:np.any([(u>=a-p)&(u<=b+p) for a,b in I],0); write('siding',u[0],P,k,w(TUNNEL)*1+w(BRIDGE,1)*2)
    for n,p,f in(('path_gallery',GALLERY,1),('path_ledge',LEDGE,0)):
        p=np.array(p,float); s_=np.r_[0,np.cumsum(np.hypot(*np.diff(p[:,:2],axis=0).T))]; a=np.arange(0,s_[-1],.25); q=np.c_[CubicSpline(s_,p[:,:2],axis=0)(a),np.interp(a,s_,p[:,2])]; q[:,2]=uniform_filter1d(q[:,2],21,mode='nearest'); q[:,2]+=(p[-1,2]-q[-1,2])*np.clip(1-(a[-1]-a)/3,0,1)+(p[0,2]-q[0,2])*np.clip(1-a/3,0,1); u,Q,k=smooth(a,q); write(n,0.,Q,k,np.full(len(u),f,np.uint8))
if __name__=='__main__':
    if sys.argv[1:]==['mine']: mine(Net(base2()).rail); sys.exit()
    os.makedirs(OUT,exist_ok=True); N=Net(base2()); l=N.rail; u,Q,k=smooth(l.x,l.P,.80); w=lambda I,p=0:np.any([(u>=a-p)&(u<=b+p) for a,b in I],0); write('rail',u[0],Q,k,w(TUNNEL)*1+w(BRIDGE,1)*2); mine(l)
    for n,l in N.ways.items():
        u,Q,k=smooth(l.s,l.P); b=np.interp(u,l.s,l.bridge.astype(float))>.5 if hasattr(l,'bridge') else np.zeros(len(u),bool); write(('path_' if l.kind=='path' else 'road_')+n,0.,Q,k,b*2)
    from cover import Tiles; import village as VV; T_=Tiles()
    for n,(hw,p) in VV.LANES.items():
        p=np.array(p,float)+[40,500]; s_=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; c=CubicSpline(s_,p,axis=0); a=np.arange(0,s_[-1],1.); q=c(a); z=T_(q[:,0],q[:,1])[0]; z=np.where(np.isfinite(z),z,np.nanmean(z)); z=uniform_filter1d(z,5,mode='nearest'); u,Q,k=smooth(a,np.c_[q,z]); write('lane_'+n,0.,Q,k,np.zeros(len(u),bool))
