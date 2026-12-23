"""quick outline of many triangles"""
import numpy as np, numba as nb
@nb.njit(cache=True)
def fill(m,P,T):
    """P picture positions of the points (x,y), T triangles; sets m to 1 where a pixel centre lies in a triangle"""
    H,W=m.shape
    for i in range(len(T)):
        x0,y0=P[T[i,0]]; x1,y1=P[T[i,1]]; x2,y2=P[T[i,2]]; lx=min(x0,x1,x2); hx=max(x0,x1,x2); ly=min(y0,y1,y2); hy=max(y0,y1,y2)
        if hx<0 or hy<0 or lx>=W or ly>=H: continue
        a=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if a==0: continue
        s=1. if a>0 else -1.; X0=max(int(np.ceil(lx-.5)),0); X1=min(int(np.floor(hx-.5)),W-1); Y0=max(int(np.ceil(ly-.5)),0); Y1=min(int(np.floor(hy-.5)),H-1)
        for y in range(Y0,Y1+1):
            v=y+.5
            for x in range(X0,X1+1):
                if m[y,x]: continue
                u=x+.5
                if s*((x1-x0)*(v-y0)-(u-x0)*(y1-y0))>=0 and s*((x2-x1)*(v-y1)-(u-x1)*(y2-y1))>=0 and s*((x0-x2)*(v-y2)-(u-x2)*(y0-y2))>=0: m[y,x]=1
@nb.njit(cache=True,fastmath=True)
def deep(Z,I,P,z,T,k):
    """like fill, but keeps the nearest distance and the number k of the vehicle; P picture positions, z distance along the lens axis of every point"""
    H,W=Z.shape
    for i in range(len(T)):
        a_,b_,c_=T[i,0],T[i,1],T[i,2]; z0,z1,z2=z[a_],z[b_],z[c_]
        if z0<.3 or z1<.3 or z2<.3: continue
        x0,y0=P[a_]; x1,y1=P[b_]; x2,y2=P[c_]; lx=min(x0,x1,x2); hx=max(x0,x1,x2); ly=min(y0,y1,y2); hy=max(y0,y1,y2)
        if hx<0 or hy<0 or lx>=W or ly>=H: continue
        X0=max(int(np.ceil(lx-.5)),0); X1=min(int(np.floor(hx-.5)),W-1); Y0=max(int(np.ceil(ly-.5)),0); Y1=min(int(np.floor(hy-.5)),H-1)
        if X1<X0 or Y1<Y0:                                                                   # thinner than a pixel: it still marks the pixel it lies in
            x=int((x0+x1+x2)/3); y=int((y0+y1+y2)/3); q=(z0+z1+z2)/3
            if 0<=x<W and 0<=y<H and q<Z[y,x]: Z[y,x]=q; I[y,x]=k
            continue
        a=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if a==0: continue
        w0,w1,w2=1/z0,1/z1,1/z2
        for y in range(Y0,Y1+1):
            v=y+.5
            for x in range(X0,X1+1):
                u=x+.5; e2=((x1-x0)*(v-y0)-(u-x0)*(y1-y0))/a; e0=((x2-x1)*(v-y1)-(u-x1)*(y2-y1))/a; e1=1-e0-e2
                if e0<0 or e1<0 or e2<0: continue
                q=1/(e0*w0+e1*w1+e2*w2)
                if q<Z[y,x]: Z[y,x]=q; I[y,x]=k
