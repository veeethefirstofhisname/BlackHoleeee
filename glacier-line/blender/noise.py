import numpy as np, numba as nb
from numba import njit,prange
@njit(inline='always')
def _h(x,y,z,s):
    h=(x*374761393+y*668265263+z*2147483647+s*1274126177)&0xffffffff
    h=((h^(h>>13))*1274126177)&0xffffffff; h=((h^(h>>16))*2246822519)&0xffffffff
    return h^(h>>13)
@njit(inline='always')
def _g(h,x,y,z):
    k=h&15; u=x if k<8 else y; v=y if k<4 else (x if (k==12 or k==14) else z)
    return (u if (k&1)==0 else -u)+(v if (k&2)==0 else -v)
@njit(inline='always')
def _p(x,y,z,s):
    xi=int(np.floor(x)); yi=int(np.floor(y)); zi=int(np.floor(z)); x-=xi;y-=yi;z-=zi
    u=x*x*x*(x*(x*6-15)+10); v=y*y*y*(y*(y*6-15)+10); w=z*z*z*(z*(z*6-15)+10)
    a=_g(_h(xi,yi,zi,s),x,y,z);b=_g(_h(xi+1,yi,zi,s),x-1,y,z);c=_g(_h(xi,yi+1,zi,s),x,y-1,z);d=_g(_h(xi+1,yi+1,zi,s),x-1,y-1,z)
    e=_g(_h(xi,yi,zi+1,s),x,y,z-1);f=_g(_h(xi+1,yi,zi+1,s),x-1,y,z-1);g=_g(_h(xi,yi+1,zi+1,s),x,y-1,z-1);h=_g(_h(xi+1,yi+1,zi+1,s),x-1,y-1,z-1)
    p=a+u*(b-a); q=c+u*(d-c); r=e+u*(f-e); t=g+u*(h-g); m=p+v*(q-p); n=r+v*(t-r); return m+w*(n-m)
@njit(parallel=True)
def _fbm(X,Y,Z,octv,lac,gain,seed,mode):
    o=np.empty(X.size,np.float32)
    for i in prange(X.size):
        a=1.0;f=1.0;s=0.0;t=0.0;w=1.0; x=X[i]*.8+Y[i]*.36-Z[i]*.48+.37; y=-X[i]*.6+Y[i]*.48-Z[i]*.64+.71; z=Y[i]*.8+Z[i]*.6+.19
        for k in range(octv):
            n=_p(x*f+k*5.17,y*f-k*3.31,z*f+k*7.77,seed+k*17); x,y,z=(x*.36+y*.8+z*.48),(-x*.8+y*.0+z*.6),(x*.48-y*.6+z*.64)
            if mode==0: s+=a*n
            elif mode==1: r=1-abs(n)*1.6; r=max(r,0.); r=r*r*w; w=min(max(r*1.6,0.),1.); s+=a*r
            else: s+=a*abs(n)
            t+=a; a*=gain; f*=lac
        o[i]=s/t
    return o
def fbm(x,y,z=0.,oct=5,lac=2.03,gain=.5,seed=1,mode=0,scale=1.):
    x,y,z=np.broadcast_arrays(np.asarray(x,np.float64),np.asarray(y,np.float64),np.asarray(z,np.float64)); sh=x.shape
    return _fbm((x/scale).ravel(),(y/scale).ravel(),(z/scale).ravel(),oct,lac,gain,seed,mode).reshape(sh)
def ridged(*a,**k): return fbm(*a,mode=1,**k)
def billow(*a,**k): return fbm(*a,mode=2,**k)
@njit(parallel=True)
def _worley(X,Y,Z,seed):
    o=np.empty((X.size,2),np.float32); ids=np.empty(X.size,np.int64)
    for i in prange(X.size):
        xi=int(np.floor(X[i]));yi=int(np.floor(Y[i]));zi=int(np.floor(Z[i])); d1=9.;d2=9.;b=0
        for a in range(-1,2):
            for c in range(-1,2):
                for e in range(-1,2):
                    h=_h(xi+a,yi+c,zi+e,seed); px=xi+a+(h&1023)/1023.; py=yi+c+((h>>10)&1023)/1023.; pz=zi+e+((h>>20)&1023)/1023.
                    d=(px-X[i])**2+(py-Y[i])**2+(pz-Z[i])**2
                    if d<d1: d2=d1;d1=d;b=h
                    elif d<d2: d2=d
        o[i,0]=np.sqrt(d1);o[i,1]=np.sqrt(d2);ids[i]=b
    return o,ids
def worley(x,y,z=0.,seed=1,scale=1.):
    x,y,z=np.broadcast_arrays(np.asarray(x,np.float64),np.asarray(y,np.float64),np.asarray(z,np.float64)); sh=x.shape
    o,i=_worley((x/scale).ravel(),(y/scale).ravel(),(z/scale).ravel(),seed); return o[:,0].reshape(sh),o[:,1].reshape(sh),i.reshape(sh)
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def smax(a,b,k): h=np.clip(.5+.5*(a-b)/k,0,1); return b+(a-b)*h+k*h*(1-h)
def smin(a,b,k): return -smax(-a,-b,k)

@njit
def erode(H,n,cell,seed,iters=64,inertia=.08,cap=5.,minslope=.01,dep=.25,ero=.35,evap=.02,grav=6.,rad=2):
    """rain drops that carry material downhill"""
    ny,nx=H.shape; np.random.seed(seed)
    for q in range(n):
        x=np.random.random()*(nx-3)+1; y=np.random.random()*(ny-3)+1; dx=0.;dy=0.;v=1.;w=1.;s=0.
        for it in range(iters):
            i=int(y);j=int(x);u=x-j;t=y-i
            a=H[i,j];b=H[i,j+1];c=H[i+1,j];d=H[i+1,j+1]
            gx=((b-a)*(1-t)+(d-c)*t)/cell;gy=((c-a)*(1-u)+(d-b)*u)/cell;h0=(a*(1-u)+b*u)*(1-t)+(c*(1-u)+d*u)*t
            dx=dx*inertia-gx*(1-inertia);dy=dy*inertia-gy*(1-inertia);l=np.sqrt(dx*dx+dy*dy)
            if l<1e-6: break
            dx/=l;dy/=l;xn=x+dx;yn=y+dy
            if xn<1 or yn<1 or xn>=nx-2 or yn>=ny-2: break
            i2=int(yn);j2=int(xn);u2=xn-j2;t2=yn-i2
            h1=(H[i2,j2]*(1-u2)+H[i2,j2+1]*u2)*(1-t2)+(H[i2+1,j2]*(1-u2)+H[i2+1,j2+1]*u2)*t2; dh=h1-h0
            C=max(-dh/cell,minslope)*v*w*cap
            if s>C or dh>0:
                e=min(dh,s) if dh>0 else (s-C)*dep; s-=e
                H[i,j]+=e*(1-u)*(1-t);H[i,j+1]+=e*u*(1-t);H[i+1,j]+=e*(1-u)*t;H[i+1,j+1]+=e*u*t
            else:
                e=min((C-s)*ero,-dh); s+=e; W=0.
                for m in range(-rad,rad+1):
                    for k in range(-rad,rad+1): W+=max(0.,rad+.5-np.sqrt(m*m+k*k))
                for m in range(-rad,rad+1):
                    for k in range(-rad,rad+1):
                        ii=i+m;jj=j+k
                        if 0<=ii<ny and 0<=jj<nx: H[ii,jj]-=e*max(0.,rad+.5-np.sqrt(m*m+k*k))/W
            v=np.sqrt(max(v*v-dh*grav,0.01)); w*=1-evap; x=xn;y=yn
    return H
