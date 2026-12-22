"""fractured rock: every joint block is a tilted plane, at several sizes, with open cracks between them"""
from noise import *
from noise import _h,_fbm
@njit(parallel=True)
def _facet(X,Y,Z,seed,w,tilt):
    n=X.size; o=np.empty(n,np.float32); e=np.empty(n,np.float32); ids=np.empty(n,np.int64)
    for i in prange(n):
        xi=int(np.floor(X[i]));yi=int(np.floor(Y[i]));zi=int(np.floor(Z[i])); d1=99.;d2=99.;h1=0;h2=0;ax=0.;ay=0.;az=0.;bx=0.;by=0.;bz=0.
        for a in range(-1,2):
            for c in range(-1,2):
                for k in range(-1,2):
                    h=_h(xi+a,yi+c,zi+k,seed); px=xi+a+.12+.76*(h&1023)/1023.; py=yi+c+.12+.76*((h>>10)&1023)/1023.; pz=zi+k+.12+.76*((h>>20)&1023)/1023.
                    dx=X[i]-px;dy=Y[i]-py;dz=Z[i]-pz; d=dx*dx+dy*dy+dz*dz
                    if d<d1: d2=d1;h2=h1;bx=ax;by=ay;bz=az; d1=d;h1=h;ax=dx;ay=dy;az=dz
                    elif d<d2: d2=d;h2=h;bx=dx;by=dy;bz=dz
        r1=_h(h1&0xffff,h1>>16,7,seed+3); r2=_h(h2&0xffff,h2>>16,7,seed+3)
        f1=((r1&1023)/511.5-1)+tilt*(((r1>>10&1023)/511.5-1)*ax+((r1>>20&1023)/511.5-1)*ay+(((r1>>5)&1023)/511.5-1)*az)
        f2=((r2&1023)/511.5-1)+tilt*(((r2>>10&1023)/511.5-1)*bx+((r2>>20&1023)/511.5-1)*by+(((r2>>5)&1023)/511.5-1)*bz)
        g=np.sqrt(d2)-np.sqrt(d1); t=min(g/w,1.); t=t*t*(3-2*t); o[i]=f1*(.5+.5*t)+f2*(.5-.5*t); e[i]=g; ids[i]=h1
    return o,e,ids
def facet(p,cell,seed,w=.10,tilt=1.6,warp=.075):
    """p (n,3) in the rock's own axes: along the bedding, across, up. Returns height -1..1, distance to the joint, block id"""
    q=p/np.asarray(cell,float); W=[_fbm(q[:,0]*1.7,q[:,1]*1.7,q[:,2]*1.7,3,2.03,.5,seed+50+k,0) for k in range(3)]; q=q+np.stack(W,1)*warp*2
    return _facet(q[:,0],q[:,1],q[:,2],seed,w,tilt)
def bedded(P,strike=20.,dip=14.):
    """world position to the axes of the rock layers"""
    a,b=np.radians(strike),np.radians(dip); x=P[:,0]*np.cos(a)+P[:,1]*np.sin(a); y=-P[:,0]*np.sin(a)+P[:,1]*np.cos(a); return np.stack([x*np.cos(b)+P[:,2]*np.sin(b),y,-x*np.sin(b)+P[:,2]*np.cos(b)],1)
def limestone(P,seed=1,big=1.,fine=True):
    """outward relief in metres, plus how deep in a crack or hollow each point is"""
    q=bedded(P); L=[((12.,12.,24.),2.5*big,.055,1.25),((4.8,4.8,9.0),1.05*big,.055,1.35),((2.0,2.0,2.7),.30,.06,1.25),((.85,.85,.80),.085,.08,1.2)]
    if fine: L.append(((.32,.32,.26),.026,.11,1.2))
    h=np.zeros(len(P)); cr=np.zeros(len(P)); tone=np.zeros(len(P))
    for i,(c,a,w,t) in enumerate(L):
        f,e,j=facet(q,c,seed+i*11,w,t); m=min(c); ck=np.exp(-(e*m/(.055*m**.55))**2); br=ss(-.15,.35,_fbm(q[:,0]/c[0]*.9,q[:,1]/c[1]*.9,q[:,2]/c[2]*.9,3,2.03,.5,seed+90+i,0)+.12)        # joints open in some places, closed in others
        h+=a*f-a*.55*ck*br; cr=np.maximum(cr,ck*br*[1.,.95,.8,.6,.45][i]); tone+=((j>>7)%1000/500.-1)*[.30,.35,.35,.25,.15][i]
    b=q[:,2]; ly=_fbm(q[:,0]*.02,q[:,1]*.02,b*.42,4,2.1,.55,seed+7,0); h+=ly*1.15*big                                                                  # softer and harder layers
    h+=_fbm(P[:,0]*1.1,P[:,1]*1.1,P[:,2]*1.1,5,2.1,.55,seed+8,1)*.075
    return h.astype(np.float32),cr.astype(np.float32),tone.astype(np.float32)
