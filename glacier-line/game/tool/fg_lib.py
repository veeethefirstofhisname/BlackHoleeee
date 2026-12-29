"""figure: quick helpers (numba): pictures in the places of a mesh, hairs drawn into pictures, light that reaches the points of a mesh, and a small renderer to look at the result without Blender.
Person space everywhere: metres, x right, y ahead, z up. Picture coordinates: u to the right, v up, as in Blender; rows of a picture run from above."""
import math,numpy as np,numba as nb,cv2
cv2.setNumThreads(2)
srgb=lambda x:np.where(x<=.0031308,x*12.92,1.055*np.clip(x,1e-9,None)**(1/2.4)-.055)
linear=lambda x:np.where(x<=.04045,x/12.92,((np.clip(x,0,1)+.055)/1.055)**2.4)
unit=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
def normals(v,f,w=None):
    """directions of the points, triangles counted by their angle (as Blender and Unreal do it)"""
    n=np.zeros_like(v,float); a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]]; q=unit(np.cross(b-a,c-a))
    for i in range(3): p,x,y=v[f[:,i]],v[f[:,(i+1)%3]],v[f[:,(i+2)%3]]; an=np.arccos(np.clip((unit(x-p)*unit(y-p)).sum(1),-1,1)); np.add.at(n,f[:,i],q*an[:,None])
    return unit(n)
def tangents(v,n,uv,f):
    """MikkTSpace for points that are already split where picture coordinates or directions differ: (points,4), the last number is the side of the third direction"""
    d1,d2=v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]; t1,t2=uv[f[:,1]]-uv[f[:,0]],uv[f[:,2]]-uv[f[:,0]]; ar=t1[:,0]*t2[:,1]-t1[:,1]*t2[:,0]; s=np.where(ar>0,1.,-1.); os_=unit((t2[:,1:]*d1-t1[:,1:]*d2)*s[:,None]*1.); T=np.zeros((len(v),3)); S=np.zeros(len(v)); ok=np.abs(ar)>1e-14
    for i in range(3):
        k=f[:,i]; N=n[k]; p,x,y=v[k],v[f[:,(i+1)%3]],v[f[:,(i+2)%3]]; e1,e2=x-p,y-p; e1=unit(e1-N*(e1*N).sum(1,keepdims=True)); e2=unit(e2-N*(e2*N).sum(1,keepdims=True)); an=np.arccos(np.clip((e1*e2).sum(1),-1,1))*ok; o=unit(os_-N*(os_*N).sum(1,keepdims=True)); np.add.at(T,k,o*an[:,None]); np.add.at(S,k,an*s)
    z=np.linalg.norm(T,axis=1)<1e-9
    if z.any(): h=np.where(np.abs(n[z][:,:1])<.9,np.array([[1.,0,0]]),np.array([[0,1.,0]])); T[z]=h-n[z]*(h*n[z]).sum(1,keepdims=True)
    return np.c_[unit(T),np.where(S<0,-1.,1.)]
# ------------------------------------------------------------------ pictures in the places of a mesh
@nb.njit(cache=True,fastmath=True)
def _tan(uv,f,N,T,obj,out,mask,flip):
    H,W=obj.shape[:2]
    for t in range(len(f)):
        a,b,c=f[t]; ax,ay=uv[a,0]*W-.5,(1-uv[a,1])*H-.5; bx,by=uv[b,0]*W-.5,(1-uv[b,1])*H-.5; cx,cy=uv[c,0]*W-.5,(1-uv[c,1])*H-.5; D=(bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
        if abs(D)<1e-12: continue
        for y in range(max(0,int(math.floor(min(ay,by,cy)))),min(H-1,int(math.ceil(max(ay,by,cy))))+1):
            for x in range(max(0,int(math.floor(min(ax,bx,cx)))),min(W-1,int(math.ceil(max(ax,bx,cx))))+1):
                w1=((x-ax)*(cy-ay)-(y-ay)*(cx-ax))/D; w2=((bx-ax)*(y-ay)-(by-ay)*(x-ax))/D; w0=1-w1-w2
                if w0<-.002 or w1<-.002 or w2<-.002: continue
                nx=N[a,0]*w0+N[b,0]*w1+N[c,0]*w2; ny=N[a,1]*w0+N[b,1]*w1+N[c,1]*w2; nz=N[a,2]*w0+N[b,2]*w1+N[c,2]*w2; l=1/math.sqrt(nx*nx+ny*ny+nz*nz+1e-20); nx*=l; ny*=l; nz*=l
                tx=T[a,0]*w0+T[b,0]*w1+T[c,0]*w2; ty=T[a,1]*w0+T[b,1]*w1+T[c,1]*w2; tz=T[a,2]*w0+T[b,2]*w1+T[c,2]*w2; l=1/math.sqrt(tx*tx+ty*ty+tz*tz+1e-20); tx*=l; ty*=l; tz*=l; s=1. if T[a,3]+T[b,3]+T[c,3]>0 else -1.
                qx,qy,qz=(ny*tz-nz*ty)*s,(nz*tx-nx*tz)*s,(nx*ty-ny*tx)*s
                ox,oy,oz=obj[y,x,0]/32767.5-1,obj[y,x,1]/32767.5-1,obj[y,x,2]/32767.5-1
                if flip: ox=-ox; oy=-oy
                if ox*ox+oy*oy+oz*oz<.2: continue
                p=ox*tx+oy*ty+oz*tz; q=ox*qx+oy*qy+oz*qz; r=ox*nx+oy*ny+oz*nz; r=max(r,.08); l=1/math.sqrt(p*p+q*q+r*r); p*=l; q*=l; r*=l
                out[y,x,0]=int((p*.5+.5)*255+.5); out[y,x,1]=int((-q*.5+.5)*255+.5); out[y,x,2]=int((r*.5+.5)*255+.5); mask[y,x]=1
def tangent_map(uv,f,N,T,obj,flip=False):
    """normals in space (16 bit, 0..65535 for -1..1) -> normal picture of this mesh, green down. Gives the picture and where there is any"""
    out=np.zeros(obj.shape[:2]+(3,),np.uint8); out[...]=(128,128,255); m=np.zeros(obj.shape[:2],np.uint8); _tan(uv.astype(np.float64),f.astype(np.int64),N.astype(np.float64),T.astype(np.float64),obj,out,m,flip); return out,m
@nb.njit(cache=True,fastmath=True)
def _paint(uv,f,A,out,mask):
    H,W,K=out.shape
    for t in range(len(f)):
        a,b,c=f[t]; ax,ay=uv[a,0]*W-.5,(1-uv[a,1])*H-.5; bx,by=uv[b,0]*W-.5,(1-uv[b,1])*H-.5; cx,cy=uv[c,0]*W-.5,(1-uv[c,1])*H-.5; D=(bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
        if abs(D)<1e-12: continue
        for y in range(max(0,int(math.floor(min(ay,by,cy)))),min(H-1,int(math.ceil(max(ay,by,cy))))+1):
            for x in range(max(0,int(math.floor(min(ax,bx,cx)))),min(W-1,int(math.ceil(max(ax,bx,cx))))+1):
                w1=((x-ax)*(cy-ay)-(y-ay)*(cx-ax))/D; w2=((bx-ax)*(y-ay)-(by-ay)*(x-ax))/D; w0=1-w1-w2
                if w0<-.002 or w1<-.002 or w2<-.002: continue
                mask[y,x]=1
                for k in range(K): out[y,x,k]=A[a,k]*w0+A[b,k]*w1+A[c,k]*w2
def spread(uv,f,A,size):
    """numbers of the points -> picture (size,size,k) and where the mesh is"""
    A=np.asarray(A,np.float32); A=A[:,None] if A.ndim==1 else A; o=np.zeros((size,size,A.shape[1]),np.float32); m=np.zeros((size,size),np.uint8); _paint(uv.astype(np.float64),f.astype(np.int64),A,o,m); return o,m
def margin(im,mask,px=24,plain=None):
    """pixels beside the islands take the nearest colour, farther away one plain colour: nothing else is in the picture"""
    if mask.all(): return im
    d,l=cv2.distanceTransformWithLabels((mask==0).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); yy,xx=np.nonzero(mask); at=np.zeros(l.max()+1,np.int64); at[l[yy,xx]]=yy*mask.shape[1]+xx; near=(mask==0)&(d<=px); far=(mask==0)&~near; fl=im.reshape(mask.size,-1); o=im.copy(); o[near]=fl[at[l[near]]].reshape((-1,)+im.shape[2:]); p=plain if plain is not None else fl[mask.ravel()>0][::97].mean(0); o[far]=p; return o
# ------------------------------------------------------------------ hairs drawn into pictures
@nb.njit(cache=True,fastmath=True)
def _scan(out,x0,y0,X,Y,R,C,al,W,H):
    """one hair after the other, back to front; each runs down the picture. out: colour times cover, cover, bend, depth"""
    for i in range(X.shape[0]):
        n=X.shape[1]; j=0; ya=max(0,int(math.ceil(Y[i,0]))); yb=min(H-1,int(math.floor(Y[i,n-1])))
        for y in range(ya,yb+1):
            while j<n-2 and Y[i,j+1]<y: j+=1
            d=Y[i,j+1]-Y[i,j]; u=(y-Y[i,j])/d if d>1e-6 else 0.; x=X[i,j]+(X[i,j+1]-X[i,j])*u; r=R[i,j]+(R[i,j+1]-R[i,j])*u; sl=(X[i,j+1]-X[i,j])/max(d,1e-6); r*=math.sqrt(1+sl*sl); t=(j+u)/(n-1); a_=al[i]*min(1.,2*r); r=max(r,.5)
            for q in range(max(0,int(math.floor(x-r-.5))),min(W-1,int(math.ceil(x+r+.5)))+1):
                e=q-x; c=min(max(r+.5-abs(e),0.),1.)*a_
                if c<=.003: continue
                p=out[y0+y,x0+q]; k=min(max(e/r,-1.),1.); g=1-c
                for z in range(3): p[z]=p[z]*g+(C[i,0,z]*(1-t)+C[i,1,z]*t)*c
                p[3]=p[3]*g+c; p[4]=p[4]*g+k*c; p[5]=p[5]*g+C[i,0,3]*c
@nb.njit(cache=True,fastmath=True)
def _short(out,P,R,C,al):
    """short hairs that lie in any direction, on a picture that is already there: out (H,W,k) colour and further layers; C: colour (k); each hair covers once"""
    H,W,K=out.shape
    for i in range(P.shape[0]):
        n=P.shape[1]; m=R[i,0]+1.5; x0=max(0,int(P[i,:,0].min()-m)); x1=min(W-1,int(P[i,:,0].max()+m)+1); y0=max(0,int(P[i,:,1].min()-m)); y1=min(H-1,int(P[i,:,1].max()+m)+1)
        if x1<=x0 or y1<=y0 or (x1-x0)*(y1-y0)>250000: continue
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                best=0.
                for j in range(n-1):
                    ax,ay,bx,by=P[i,j,0],P[i,j,1],P[i,j+1,0],P[i,j+1,1]; dx,dy=bx-ax,by-ay; l=dx*dx+dy*dy; u=min(max(((x-ax)*dx+(y-ay)*dy)/l,0.),1.) if l>1e-9 else 0.; ex,ey=x-ax-u*dx,y-ay-u*dy; r=R[i,j]+(R[i,j+1]-R[i,j])*u; c=min(max(max(r,.5)+.5-math.sqrt(ex*ex+ey*ey),0.),1.)*min(1.,2*r)
                    if c>best: best=c
                if best>.004:
                    best*=al[i]
                    for k in range(K): out[y,x,k]=out[y,x,k]*(1-best)+C[i,k]*best
# ------------------------------------------------------------------ depth and shade
@nb.njit(cache=True,fastmath=True)
def _depth(P,f,W,H,z):
    for t in range(len(f)):
        a,b,c=f[t]; ax,ay,bx,by,cx,cy=P[a,0],P[a,1],P[b,0],P[b,1],P[c,0],P[c,1]; D=(bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
        if abs(D)<1e-9: continue
        for y in range(max(0,int(math.ceil(min(ay,by,cy)))),min(H-1,int(math.floor(max(ay,by,cy))))+1):
            for x in range(max(0,int(math.ceil(min(ax,bx,cx)))),min(W-1,int(math.floor(max(ax,bx,cx))))+1):
                w1=((x-ax)*(cy-ay)-(y-ay)*(cx-ax))/D; w2=((bx-ax)*(y-ay)-(by-ay)*(x-ax))/D; w0=1-w1-w2
                if w0<0 or w1<0 or w2<0: continue
                d=P[a,2]*w0+P[b,2]*w1+P[c,2]*w2
                if d>z[y,x]: z[y,x]=d
@nb.njit(cache=True,fastmath=True)
def _seen(P,Nd,z,occ,sm,reach,bias):
    H,W=z.shape
    for i in range(len(P)):
        c=Nd[i]
        if c<=.02: continue
        sm[i]+=c; x,y=int(P[i,0]+.5),int(P[i,1]+.5)
        if x<0 or y<0 or x>=W or y>=H: continue
        d=z[y,x]-P[i,2]-bias
        if d>0: k=max(0.,1-d/reach); occ[i]+=c*min(1.,k*1.25)
def shade(pts,nrm,groups,rounds=72,reach=.10,px=900,seed=3):
    """how much of the light from all around reaches the points: 1 all, 0 nothing. groups: [(points, triangles, weight)] of what stands in the way; things farther than reach do not count, because arms and heads move"""
    g=np.random.default_rng(seed); i=np.arange(rounds)+.5; ph=np.arccos(1-2*i/rounds); th=math.pi*(1+5**.5)*i; D=np.stack([np.cos(th)*np.sin(ph),np.sin(th)*np.sin(ph),np.cos(ph)],1); lo,hi=pts.min(0)-.02,pts.max(0)+.02; c=(lo+hi)/2; r=np.linalg.norm(hi-lo)/2; k=px/(2*r); sm=np.zeros(len(pts)); oc=np.zeros(len(pts)); reach_=reach
    keep=[]
    for v,f,w in groups:
        inside=((v>lo-reach)&(v<hi+reach)).all(1); f=f[inside[f].any(1)]; len(f) and keep.append((v,f,w))
    for d in D:
        h=np.array([0,0,1.]) if abs(d[2])<.9 else np.array([1.,0,0]); a=unit(np.cross(h,d)); b=np.cross(d,a); B=np.stack([a*k,b*k,d]); off=np.array([px/2,px/2,0]); P=(pts-c)@B.T+off; Nd=nrm@d; sm_=np.zeros(len(pts)); worst=np.zeros(len(pts))
        for v,f,w in keep: z=np.full((px,px),-1e9); _depth((v-c)@B.T+off,f.astype(np.int64),px,px,z); o=np.zeros(len(pts)); sm_[:]=0; _seen(P,Nd,z,o,sm_,reach_,2.2/k); worst=np.maximum(worst,o*w)
        sm+=np.maximum(Nd,0)*(Nd>.02); oc+=worst
    return 1-oc/np.maximum(sm,1e-6)
# ------------------------------------------------------------------ a small renderer
@nb.njit(cache=True,fastmath=True)
def _raster(P,f,uv,al,cut,seed,W,H,z,ids,b1,b2,part):
    """P: x, y in pixels, 1/distance; the nearest triangle wins. al: cover of the picture, tested against a number that is another one in every pixel and round"""
    ah,aw=al.shape
    for t in range(len(f)):
        a,b,c=f[t]; wa,wb,wc=P[a,2],P[b,2],P[c,2]
        if wa<=0 or wb<=0 or wc<=0: continue
        ax,ay,bx,by,cx,cy=P[a,0],P[a,1],P[b,0],P[b,1],P[c,0],P[c,1]; D=(bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
        if abs(D)<1e-9: continue
        for y in range(max(0,int(math.ceil(min(ay,by,cy)))),min(H-1,int(math.floor(max(ay,by,cy))))+1):
            for x in range(max(0,int(math.ceil(min(ax,bx,cx)))),min(W-1,int(math.floor(max(ax,bx,cx))))+1):
                w1=((x-ax)*(cy-ay)-(y-ay)*(cx-ax))/D; w2=((bx-ax)*(y-ay)-(by-ay)*(x-ax))/D; w0=1-w1-w2
                if w0<0 or w1<0 or w2<0: continue
                d=wa*w0+wb*w1+wc*w2
                if d<=z[y,x]: continue
                q1,q2=w1*wb/d,w2*wc/d
                if cut:
                    q0=1-q1-q2; u=uv[a,0]*q0+uv[b,0]*q1+uv[c,0]*q2; v=uv[a,1]*q0+uv[b,1]*q1+uv[c,1]*q2; fx=u*aw-.5; fy=(1-v)*ah-.5; ix=int(math.floor(fx)); iy=int(math.floor(fy)); ux,uy=fx-ix,fy-iy; g=0.
                    for j in range(2):
                        for i in range(2): g+=(ux if i else 1-ux)*(uy if j else 1-uy)*al[min(max(iy+j,0),ah-1),min(max(ix+i,0),aw-1)]
                    h=(x*73856093)^(y*19349663)^(seed*83492791)^(t*2654435761); h=(h^(h>>13))*1274126177; r=((h^(h>>16))&0xffff)/65536.
                    if g<=.02+r*.96: continue
                z[y,x]=d; ids[y,x]=part*16777216+t; b1[y,x]=q1; b2[y,x]=q2
@nb.njit(cache=True,fastmath=True)
def _tex(im,u,v):
    """8 bit picture, between the pixels, 0..1"""
    h,w=im.shape[:2]; fx=(u%1.)*w-.5; fy=((1-v)%1.)*h-.5; ix=int(math.floor(fx)); iy=int(math.floor(fy)); ux,uy=fx-ix,fy-iy; r=np.zeros(im.shape[2])
    for j in range(2):
        for i in range(2):
            k=(ux if i else 1-ux)*(uy if j else 1-uy); p=im[(iy+j)%h,(ix+i)%w]
            for q in range(im.shape[2]): r[q]+=k*p[q]*.00392156863
    return r
@nb.njit(cache=True,fastmath=True)
def _sky(d,kind):
    """light that comes from this direction: sky above, ground below, a bright window for the eyes"""
    t=d[2]
    if kind==0: a=np.array([.34,.33,.30]); b=np.array([.92,.96,1.]); c=np.array([.50,.66,1.]); s=.85
    elif kind==1: a=np.array([.22,.18,.13]); b=np.array([.60,.52,.50]); c=np.array([.16,.26,.52]); s=.62
    else: a=np.array([.05,.04,.03]); b=np.array([.05,.045,.04]); c=np.array([.05,.045,.04]); s=.45
    return (b+(c-b)*min(t*1.3,1.) if t>0 else b+(a-b)*min(-t*6,1.))*s
@nb.njit(cache=True,fastmath=True)
def _round(d,kind):
    """the same light gathered over the half of the world that a surface with this direction looks at. (Taking _sky itself for that drew dark patches wherever cloth leans down a few degrees)"""
    t=d[2]
    if kind==0: a=np.array([.34,.33,.30]); b=np.array([.92,.96,1.]); c=np.array([.50,.66,1.]); s=.85
    elif kind==1: a=np.array([.22,.18,.13]); b=np.array([.60,.52,.50]); c=np.array([.16,.26,.52]); s=.62
    else: a=np.array([.05,.04,.03]); b=np.array([.05,.045,.04]); c=np.array([.05,.045,.04]); s=.45
    top=b*.2+c*.8; low=a*.97+b*.03; mid=b*.35+c*.25+a*.40
    return (mid+(top-low)*.5*t+((top+low)*.5-mid)*t*t)*s
SK=np.array([[.34,.13,.07],[.9,.18,.08],[1.,.25,.1]])                              # skin: how far red, green, blue wander; how much comes through; how much shines into the edge of a shadow
@nb.njit(cache=True,fastmath=True)
def _light(ids,b1,b2,part,f,v,n,t4,uv,col,nm,orm,kind,eye,L,lc,sky,sm,SB,so,bias,img,lift,E,Al,K):
    H,W=ids.shape; sh,sw=sm.shape
    for y in range(H):
        for x in range(W):
            if ids[y,x]<0 or ids[y,x]>>24!=part: continue
            i=ids[y,x]&16777215; a,b,c=f[i]; q1,q2=b1[y,x],b2[y,x]; q0=1-q1-q2; p=v[a]*q0+v[b]*q1+v[c]*q2; N=n[a]*q0+n[b]*q1+n[c]*q2; N/=math.sqrt((N*N).sum()+1e-12); T=t4[a]*q0+t4[b]*q1+t4[c]*q2; u=uv[a]*q0+uv[b]*q1+uv[c]*q2; V=eye-p; V/=math.sqrt((V*V).sum())
            C=_tex(col,u[0],u[1]); base=np.array([(C[0]*.9479+.0521)**2.4,(C[1]*.9479+.0521)**2.4,(C[2]*.9479+.0521)**2.4]); o=_tex(orm,u[0],u[1]); g=N.copy(); T3=T[:3]-N*(T[:3]*N).sum(); T3/=math.sqrt((T3*T3).sum()+1e-12); B=np.array([N[1]*T3[2]-N[2]*T3[1],N[2]*T3[0]-N[0]*T3[2],N[0]*T3[1]-N[1]*T3[0]])*(1. if T[3]>0 else -1.)
            if (N*V).sum()<0 and kind!=1: N=-N
            m=_tex(nm,u[0],u[1])*2-1; g=T3*m[0]-B*m[1]+N*max(m[2],.05); g/=math.sqrt((g*g).sum())
            q=np.zeros(3)
            for r in range(3): q[r]=SB[r,0]*p[0]+SB[r,1]*p[1]+SB[r,2]*p[2]+so[r]
            lit=0.; cnt=0
            for j in range(-1,2):
                for k in range(-1,2):
                    X=int(q[0]+j*1.3+.5); Y=int(q[1]+k*1.3+.5); cnt+=1
                    if X<0 or Y<0 or X>=sw or Y>=sh or sm[Y,X]<=q[2]+bias: lit+=1
            lit/=cnt; nl=(g*L).sum(); nv=max((g*V).sum(),.05); h=V+L; h/=math.sqrt((h*h).sum()); nh=max((g*h).sum(),0.); vh=max((V*h).sum(),0.); rough=max(o[1],.04); a2=rough**4; Dg=a2/(math.pi*((nh*nh*(a2-1)+1)**2)+1e-9); k_=(rough+1)**2/8; ao=o[0]
            f0=.028 if kind==1 else .04; F=f0+(1-f0)*(1-vh)**5; out=np.zeros(3); R=g*(2*(g*V).sum())-V; e=(_round(g,sky)*.8+_round(N,sky)*.2)*(.30+.70*ao)*2.15
            if kind==3:                                                                  # hair: light along the strands, picture runs from the root (above) to the tip
                D3=-B; D3/=math.sqrt((D3*D3).sum()+1e-12); D3=D3+g*m[0]*.0; tl=(D3*L).sum(); tv=(D3*V).sum(); sl=math.sqrt(max(1-tl*tl,0)); s1=math.sqrt(max(1-((D3+N*.10)*h).sum()**2,0))**90; s2=math.sqrt(max(1-((D3-N*.18)*h).sum()**2,0))**22; wrap=min(max(((N*L).sum()+.45)/1.45,0),1)
                out=base*(e*1.15+lc*sl*wrap*lit*.75)+lc*lit*wrap*(s1*.055+s2*base*.60)+_sky(R,sky)*.022*ao
            else:
                sp=Dg*F/(4*max(nl,.05)*nv+1e-6)*nl/(1) if nl>0 else 0.; sp=min(sp,30.)*.5*(1/(1+k_)); fr=f0+(max(1-rough,f0)-f0)*(1-nv)**5; es=(_sky(R,sky)*(1-rough)+_round(R*(1-rough*.5)+g*rough*.5,sky)*rough)*fr*ao
                if kind==1:                                                              # skin: light comes out again beside the place where it went in, red the farthest
                    for z in range(3): w=SK[0,z]*.45; ns=(N*L).sum(); ns+=(nl-ns)*(.55+.2*z); d=min(max((ns+w)/(1+w),0.),1.); thin=.45*o[2]*max(-(N*L).sum()*.7+.10,0.)*SK[1,z]; E[y,x,z]+=e[z]+lc[z]*(d*(lit*.95+.05*(1-lit)*SK[2,z])+thin); Al[y,x,z]+=base[z]      # the light in the skin is spread over the picture later, the colour is not
                    K[y,x]+=1.
                    out+=lc*lit*sp*.9+es*.75
                else: me=o[2] if kind==0 else 0.; out=base*(e+lc*max(nl,0.)*lit)*(1-me)+lc*lit*sp*(base*me+(1-me))+es
                if kind==2:                                                              # eyes: a wet, round surface; a window mirrors in it
                    r_=R; az=math.atan2(r_[0],r_[1]); el=math.asin(min(max(r_[2],-1),1)); win=1. if (-1.05<az<-.35 and .25<el<.85) else 0.; out=base*(e*1.05+lc*max((nl+.2)/1.2,0)*(.25+.75*lit)); out+=(win*2.6+.0)*(.03+.97*(1-nv)**5)*lc*.9*min(ao*1.6,1)+_sky(r_,sky)*(.025+.6*(1-nv)**5)*ao
            img[y,x]+=out*lift
def camera(eye,at,fov,W,H): eye,at=np.array(eye,float),np.array(at,float); d=unit(at-eye); r=unit(np.cross(d,[0,0,1.])); u=np.cross(r,d); return eye,np.stack([r,u,d]),W/2/math.tan(math.radians(fov)/2)
LIGHTS=dict(day=(0,-40,34,(.92,.90,.86)),sun=(1,-58,15,(3.6,2.35,1.35)),lamp=(2,-42,34,(1.7,1.15,.62)))
SOFT=dict(day=.40,sun=.006,lamp=.045)                                                # how wide the lamp is (radians): soft daylight has no hard shadows
def through(img,E,Al,K,px,spp):
    """light that went into the skin comes out beside the place, red the farthest: px pixels for a metre"""
    if K.max()<=0: return img
    for z,(a,b) in enumerate(((.0010,.0040),(.0006,.0017),(.0004,.0009))):
        q=0.
        for s,w in((a,.55),(b,.45)): s=max(s*px,.01); g=lambda x:cv2.GaussianBlur(x,(0,0),s) if s>.3 else x; q=q+w*g(E[...,z])/np.maximum(g(K),1e-6)
        img[...,z]+=q*Al[...,z]*(K>0)
    return img
def tone(x): x=np.maximum(x,0)*.86; x=(x*(2.51*x+.03))/(x*(2.43*x+.59)+.14); return (np.clip(srgb(np.clip(x,0,1)),0,1)*255+.5).astype(np.uint8)
def mip(im,k):
    while k>1: im=cv2.resize(im,(max(im.shape[1]//2,1),max(im.shape[0]//2,1)),interpolation=cv2.INTER_AREA); im=im[...,None] if im.ndim==2 else im; k//=2
    return im
def render(parts,eye,at,fov,W,H,spp=10,light='day',bg=(.32,.33,.34),reach=None):
    """parts: dicts v n uv f, colour (h,w,3|4 sRGB), normal (green down), orm, all 8 bit as in the files, kind 0 cloth 1 skin 2 eye 3 hair, cut. Gives the picture as 8 bit rgb"""
    eye,B,S=camera(eye,at,fov,W,H); sky,az,el,lc=LIGHTS[light]; a,b=math.radians(az),math.radians(el); L=np.array([math.sin(a)*math.cos(b),math.cos(a)*math.cos(b),math.sin(b)]); lc=np.array(lc); g=np.random.default_rng(1); at=np.array(at,float); r=reach or min(1.3,np.linalg.norm(eye-at)*math.tan(math.radians(fov)/2)*max(1,H/W)*1.6+.12); Q=[]
    for p in parts:                                                                      # pictures as coarse as the view needs them
        v,f,uv=p['v'],p['f'].astype(np.int64),p['uv']; d=np.linalg.norm(v[f[:,0]]-eye,axis=1); e=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1); q=np.abs(np.cross(np.c_[uv[f[:,1]]-uv[f[:,0]],np.zeros(len(f))],np.c_[uv[f[:,2]]-uv[f[:,0]],np.zeros(len(f))])[:,2]); near=np.linalg.norm(v[f[:,0]]-at,axis=1)<r*1.5; near=near if near.any() else np.ones(len(f),bool); h=p['colour'].shape[0]; tx=np.sqrt(np.median((q/np.maximum(e,1e-14))[near]))*h*np.median(d[near])/S; k=2**int(max(0,math.floor(math.log2(max(tx,1))+.35)))
        c=np.ascontiguousarray(mip(p['colour'],min(k,h//8))); z=p.get('normal'); z=np.ascontiguousarray(mip(z,min(k,z.shape[0]//4))) if z is not None else np.full((4,4,3),(128,128,255),np.uint8); o=p.get('orm'); o=np.ascontiguousarray(mip(o,min(k,o.shape[0]//4))) if o is not None else np.full((4,4,3),(255,153,0),np.uint8); n=p['n']; Q.append((v.astype(float),f,uv.astype(float),n.astype(float),(p['t'] if 't' in p else tangents(v,n,uv,f)).astype(float),c,z,o,p.get('kind',0),(c[...,3].astype(np.float32)/255. if c.shape[2]==4 and p.get('cut') else np.ones((1,1),np.float32)),bool(p.get('cut') and c.shape[2]==4)))
    N=1536; L0=L; h=np.array([0,0,1.]); k=N/(2*r)
    def shadow(L):
      A=unit(np.cross(h,L)); b_=np.cross(L,A); SB=np.stack([A*k,b_*k,L]); so=np.array([N/2,N/2,0])-SB@at; sm=np.full((N,N),-1e9)
      for v,f,uv,*_,al,cut in Q:
        P=v@SB.T+so;
        if not cut: _depth(P,f,N,N,sm)
        else:                                                                            # hair throws a soft shadow: only triangles that are mostly closed
            u=uv[f].mean(1); s=al[np.clip(((1-u[:,1])*al.shape[0]).astype(int),0,al.shape[0]-1),np.clip((u[:,0]*al.shape[1]).astype(int),0,al.shape[1]-1)]; _depth(P,f[s>.35],N,N,sm)
      return SB,so,sm
    img=np.zeros((H,W,3)); back=np.array(bg,float); E,Al,K=np.zeros((H,W,3)),np.zeros((H,W,3)),np.zeros((H,W))
    for q in range(spp):
        a_=2.399963*q; w_=math.sqrt((q+.5)/spp)*SOFT[light]; X_=unit(np.cross(h,L0)); L=unit(L0+w_*(math.cos(a_)*X_+math.sin(a_)*np.cross(L0,X_))); SB,so,sm=shadow(L); j=g.random(2)-.5; z=np.zeros((H,W)); ids=np.full((H,W),-1,np.int64); b1=np.zeros((H,W)); b2=np.zeros((H,W))
        for i,(v,f,uv,n,t,c,nm,o,kind,al,cut) in enumerate(Q): p=(v-eye)@B.T; w=np.where(p[:,2]>.01,1/np.maximum(p[:,2],.01),-1); _raster(np.stack([W/2+p[:,0]*S*w+j[0],H/2-p[:,1]*S*w+j[1],w],1),f,uv,al,cut,q*31+i,W,H,z,ids,b1,b2,i)
        img[ids<0]+=back
        for i,(v,f,uv,n,t,c,nm,o,kind,al,cut) in enumerate(Q): _light(ids,b1,b2,i,f,v,n,t,uv,c,nm,o,kind,eye,L,lc,sky,sm,SB,so,4.*r/N+.0012,img,1.,E,Al,K)
    return tone(through(img,E,Al,K,S/max(np.linalg.norm(eye-at),.05),spp)/spp)
def sheet(tiles,path,cols=4,wide=1600,names=None):
    """several pictures in one"""
    for t,n in zip(tiles,names or []): cv2.putText(t,n,(5,14),0,.42,(255,255,255),1,cv2.LINE_AA)
    R=[]
    for i in range(0,len(tiles),cols): r=tiles[i:i+cols]; h=max(t.shape[0] for t in r); R.append(np.hstack([cv2.copyMakeBorder(t,0,h-t.shape[0],0,3,cv2.BORDER_CONSTANT,value=(60,60,60)) for t in r]))
    w=max(r.shape[1] for r in R); im=np.vstack([cv2.copyMakeBorder(r,0,3,0,w-r.shape[1],cv2.BORDER_CONSTANT,value=(60,60,60)) for r in R]); k=min(1.,wide/im.shape[1]); im=cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_AREA) if k<1 else im; cv2.imwrite(path,im[...,::-1],[1,92] if path.endswith('jpg') else []); return im.shape
