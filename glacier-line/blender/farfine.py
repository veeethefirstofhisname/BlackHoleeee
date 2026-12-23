"""the land beyond 2.6 km, meshed for one viewpoint: points go where the camera can see them. Ribs and gullies that the 30 m elevation model
smooths away are worked in. far_z(x,y,group) gives the same surface point by point, for the trees that stand on it."""
from terrain import *
from noise import _h
from numba import njit,prange; from scipy.ndimage import gaussian_filter
R0=2600.; GROUP={'hero':'hero','loco':'hero','coach':'hero','window':'hero','stream':'hero','fly':'hero','village':'village','vil_s1':'village','vil_s2':'village'}
CEN={'hero':(3.,7.,299.2,1.,49.),'village':(-205.2,2080.,31.7,1.5,38.)}                         # eye and the sector: bearing, half width
@njit(parallel=True)
def gullies(E,N,dx,dy,scale,octv,gain,seed):
    """dx,dy: unit vector up the slope. Waves across the slope, gathered from random centres, each octave bent by the ones before"""
    o=np.empty(E.size,np.float32); T=2*np.pi
    for i in prange(E.size):
        cx=-dy[i]*1.12; cy=dx[i]*1.12; a=1.; f=1.; h=0.; gx=0.; gy=0.; t=0.
        for k in range(octv):
            c,s=np.cos(k*.9),np.sin(k*.9); X=(E[i]*c+N[i]*s)/scale*f+k*17.3; Y=(-E[i]*s+N[i]*c)/scale*f-k*9.1; ux=cx-gy*.55; uy=cy+gx*.55; ax=ux*c+uy*s; ay=-ux*s+uy*c
            xi=int(np.floor(X)); yi=int(np.floor(Y)); v=0.; d1=0.; w0=1e-9
            for p in range(-1,3):
                for q in range(-1,3):
                    H=_h(xi+p,yi+q,k,seed); px=X-(xi+p)-((H&1023)/1023.-.5)*.9; py=Y-(yi+q)-(((H>>10)&1023)/1023.-.5)*.9; w=np.exp(-(px*px+py*py)*2.); m=(px*ax+py*ay)*T; v+=np.cos(m)*w; d1-=np.sin(m)*w; w0+=w
            v/=w0; d1/=w0; r=1.-2.*np.sqrt(max((1.-v)*.5,0.)); h+=a*r; gx+=a*d1*ux; gy+=a*d1*uy; t+=a; a*=gain; f*=2.03
        o[i]=h/t*1.55
    return o
_S={}
def slope(E,N,sig=5.):
    if sig not in _S: Z=gaussian_filter(Z10.astype(np.float32),sig); gi,gj=np.gradient(Z,10.); _S[sig]=(gj,-gi)
    i,j=(5192000-N)/10-.5,(E-405000)/10-.5; sx,sy=(map_coordinates(q,[i,j],order=1,mode='nearest') for q in _S[sig]); return sx,sy,np.hypot(sx,sy)+1e-6
_F=None
def old(x,y):
    """the older ring mesh, for a seam without a step"""
    global _F
    if _F is None: _F=np.load(G+'far.npz')['front_v'][...,2]
    r=np.hypot(x,y); a=np.degrees(np.arctan2(x,y)); return map_coordinates(_F,[np.log(np.maximum(r,121)/120.)/np.log(52000/120.)*(_F.shape[0]-1),(a+46)/92*(_F.shape[1]-1)],order=1,mode='nearest')
def fine(x,y):
    h=height(x,y); E,N=to_map(x,y); sx,sy,sl=slope(E,N); sl_=sl*EX; land=ss(4,60,h); k=np.clip(sl_*1.1-.12,0,1)*land
    g=gullies(np.ravel(E),np.ravel(N),np.ravel(sx/sl),np.ravel(sy/sl),330.,5,.50,71).reshape(np.shape(x)); wild=.7+.9*fbm(E,N,scale=1800,oct=3,seed=72); up=ss(1100,1900,h)
    return h+((ridged(E,N,scale=260,oct=6,seed=41)-.42)*46+fbm(E,N,scale=90,oct=4,seed=42)*12)*k+g*np.clip(sl_*1.3-.30,0,1.1)*land*np.clip(wild,.15,1.6)*(20+26*up)
def far_z(x,y,group='hero'):
    c=CEN[group]; d=np.hypot(x-c[0],y-c[1]); k=ss(R0,R0+1100,d); z=np.empty(np.shape(x)); a=np.abs((np.degrees(np.arctan2(x-c[0],y-c[1]))-c[3]+180)%360-180)<c[4]; m=(k>0)&a; z[~m]=old(x[~m],y[~m])
    if m.any(): z[m]=old(x[m],y[m])*(1-k[m])+fine(x[m],y[m])*k[m]
    return z
def rows(e_,rf,K,cap=12.,base=.05,sig=(2.5,9.)):
    """for every bearing the distances at which the surface gets a point; e_: tangent of elevation on a fine grid"""
    hid=np.maximum.accumulate(e_,0)-e_; vis=np.exp(-np.clip(hid-.0008,0,1)/.0012); de=np.abs(np.gradient(e_,axis=0))*2742.; d=gaussian_filter(vis*np.minimum(de,cap)*(1+.5*(de>1))+base,sig)
    c=np.cumsum(d,0); c=(c-c[0])/(c[-1]-c[0]); u=np.linspace(0,1,K); return np.stack([np.interp(u,c[:,j],rf) for j in range(e_.shape[1])],1)
def build(group,n=2300,K=680):
    t=time.time(); cx,cy,cz,yaw,hw=CEN[group]; az=np.radians(np.linspace(yaw-hw,yaw+hw,n)); rf=R0*(52000/R0)**np.linspace(0,1,1500); R,A=np.meshgrid(rf,az[::3],indexing='ij'); H=np.maximum(dem_(cx+R*np.sin(A),cy+R*np.cos(A)),0)
    r=rows((H-cz)/R,rf,K,sig=(2.5,4.)); r=np.stack([np.interp(np.arange(n),np.arange(0,n,3),q) for q in r]); r[0]=R0; A=np.broadcast_to(az,r.shape); x,y=cx+r*np.sin(A),cy+r*np.cos(A); z=far_z(x,y,group); E,N=to_map(x,y)
    print(group,'points',z.shape,'step median',np.median(np.diff(r,axis=0)[r[1:]<16000]).round(1),'m',round(time.time()-t,1),'s'); z[z<1.2]=-6-(1.2-z[z<1.2])*2
    np.savez(G+f'far_{group}.npz',v=np.stack([x,y,z],-1).astype(np.float32),uv=np.stack([(E-405000)/65000,1-(5192000-N)/54000],-1).astype(np.float32))
def dem_(x,y): return height(x,y)
if __name__=='__main__':
    for g_ in sys.argv[1:] or ['hero','village']: build(g_)
