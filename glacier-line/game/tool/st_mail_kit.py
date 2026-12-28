"""shapes for the mail carriage. Every edge is round and shaded exactly, every part knows its grain (UV in metres), which piece it is (a), where hands and years
rub it (cav: 0 dirt in a corner, .5 plain, 1 worn edge) and where dust was wiped off (wet: 1 clean)"""
import math,numpy as np
from scipy.interpolate import CubicSpline
E3=np.eye(3)
def unit(v): v=np.asarray(v,float); return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
def rot(ax,deg):
    a=math.radians(deg); u=unit(ax); K=np.array([[0,-u[2],u[1]],[u[2],0,-u[0]],[-u[1],u[0],0]]); return E3+math.sin(a)*K+(1-math.cos(a))*K@K
def frame(z,x=None):
    """a turn whose third column looks along z"""
    z=unit(z); x=np.array([0,0,1.] if abs(z[2])<.9 else [1.,0,0]) if x is None else np.asarray(x,float); x=unit(x-z*(x@z)); return np.stack([x,np.cross(z,x),z],1)
def fil(P,r=0.,seg=3,close=True):
    """a line of points with its corners rounded: points, normals to the right of the way (outwards when it runs counter-clockwise), and 1 at outer corners, 0 at inner ones"""
    P=np.asarray(P,float); n=len(P); r=np.broadcast_to(np.asarray(r,float),(n,)); S=np.roll(P,-1,0)-P; L=np.linalg.norm(S,axis=1); d=S/np.maximum(L,1e-12)[:,None]; N=np.stack([d[:,1],-d[:,0]],1); Q,M,C=[],[],[]
    for i in range(n):
        if not close and i in(0,n-1): Q.append(P[i]); M.append(N[0] if i==0 else N[n-2]); C.append(.5); continue
        a,b=d[i-1],d[i]; cr=a[0]*b[1]-a[1]*b[0]; co=max(min(a@b,1.),-1.); th=math.atan2(abs(cr),co); e=1. if cr>0 else 0.
        if th<.02: Q.append(P[i]); M.append(unit(N[i-1]+N[i])); C.append(.5); continue
        k=min(r[i]*math.tan(th/2),L[i-1]*.48,L[i]*.48)
        if k<1e-6: Q+=[P[i],P[i]]; M+=[N[i-1],N[i]]; C+=[e*.5+.25]*2; continue
        R=k/math.tan(th/2); c=P[i]-a*k+(-N[i-1] if cr>0 else N[i-1])*R; s=max(seg,int(math.ceil(th/.5))) if seg>1 else 1
        for j in range(s+1):
            w=th*j/s*(1 if cr>0 else -1); m=np.array([N[i-1][0]*math.cos(w)-N[i-1][1]*math.sin(w),N[i-1][0]*math.sin(w)+N[i-1][1]*math.cos(w)]); Q.append(c+m*R*(1 if cr>0 else -1)); M.append(m); C.append(.5+(e-.5)*(1 if 0<j<s else .35))
    return np.array(Q),np.array(M),np.array(C)
def rect(w,h,r=.002,cx=0.,cy=0.,seg=2): return fil([(cx-w/2,cy-h/2),(cx+w/2,cy-h/2),(cx+w/2,cy+h/2),(cx-w/2,cy+h/2)],r,seg)
def ring(n,r=1.): t=np.arange(n)*2*np.pi/n; return np.stack([np.cos(t),np.sin(t)],1)*r
def line(P,n=40):
    P=np.asarray(P,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; return CubicSpline(d,P)(np.linspace(0,d[-1],n))
def bend(P,r=.05,n=6):
    P=[np.asarray(p,float) for p in P]; Q=[P[0]]; r=np.broadcast_to(r,len(P))
    for a,b,c,q in zip(P[:-2],P[1:-1],P[2:],r[1:-1]):
        u,w=a-b,c-b; lu,lw=np.linalg.norm(u),np.linalg.norm(w); k=min(q,lu*.48,lw*.48); p0,p1=b+u/lu*k,b+w/lw*k; Q+=[p0*(1-t)**2+2*b*t*(1-t)+p1*t*t for t in np.linspace(0,1,n)]
    return np.array(Q+[P[-1]])
def ears(P):
    """triangles that fill a line without holes, the points stay as they are"""
    from mathutils.geometry import tessellate_polygon; from mathutils import Vector; P=np.asarray(P,float); f=np.array(tessellate_polygon([[Vector((x,y,0)) for x,y in P]])).reshape(-1,3); e1,e2=P[f[:,1]]-P[f[:,0]],P[f[:,2]]-P[f[:,0]]; z=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]; f[z<0]=f[z<0][:,::-1]; return f
class MK:
    def __init__(s,seed=1): s.L=[]; s.n=0; s.g=np.random.default_rng(seed); s.R=None; s.t=np.zeros(3); s.stack=[]; s.wash=None
    def push(s,R=None,t=(0,0,0)):
        """everything that follows is turned and moved, until pop"""
        R=E3 if R is None else np.asarray(R,float); t=np.asarray(t,float); s.stack.append((s.R,s.t)); s.R,s.t=(R,t) if s.R is None else (s.R@R,s.R@t+s.t); return s
    def pop(s): s.R,s.t=s.stack.pop(); return s
    def add(s,v,q,n=None,uv=None,m=0,a=None,c=.5,w=0.,tc=None):
        v=np.asarray(v,float).reshape(-1,3); q=np.asarray(q,np.int64); q=np.concatenate([q,q[:,2:3]],1) if q.shape[1]==3 else q; k=len(v); n=np.zeros((k,3)) if n is None else np.broadcast_to(np.asarray(n,float),(k,3)); a=s.g.random() if a is None else a
        if s.R is not None:
            v=v@s.R.T+s.t; n=n@s.R.T
            if np.linalg.det(s.R)<0:
                tr=q[:,2]==q[:,3]; q=q[:,::-1].copy(); q[tr]=np.stack([q[tr,1],q[tr,2],q[tr,3],q[tr,3]],1) if tr.any() else q[tr]
                f=lambda x:(lambda y:(y.__setitem__(tr,np.stack([y[tr][:,1],y[tr][:,2],y[tr][:,3],y[tr][:,3]],1)) if tr.any() else None,y)[1])(np.array(x)[:,::-1].copy())
                uv=f(uv) if uv is not None and np.ndim(uv)==3 else uv; tc=f(tc) if tc is not None and np.ndim(tc)==3 else tc
        co=lambda x,d:None if x is None else np.asarray(x,float) if np.ndim(x)==3 else np.asarray(x,float).reshape(k,d)[q]
        uv=np.zeros((len(q),4,2)) if uv is None else co(uv,2); tc=co(tc,3); full=lambda x:np.broadcast_to(np.asarray(x(v) if callable(x) else x,float),(k,)).copy(); s.L.append((v,q+s.n,n,uv,np.broadcast_to(m,(len(q),)).copy(),full(a),full(c),full(w),tc)); s.n+=k; return s
    def copy(s,o,R=None,t=(0,0,0),da=0.):
        """another kit, turned and moved"""
        s.push(R,t); [s.add(v,q-off,n,uv,m,(a+da)%1 if da else a,c,w,tc) for (v,q,n,uv,m,a,c,w,tc),off in zip(o.L,np.r_[0,np.cumsum([len(x[0]) for x in o.L])[:-1]])]; s.pop(); return s
    # ---- flat and straight things
    def box(s,c,size,R=None,r=.002,m=0,a=None,g=None,ins=0.,ce=1.,w=0.,v0=None,u0=None,seg=1,tc=None):
        """a board or block with round edges. g: axis of the grain (default the longest). ins: how far the worn edge reaches into the faces. v0: where the middle of the wide face lies across the picture (metres)"""
        h=np.asarray(size,float)/2; r=min(r,h.min()*.98); g=int(np.argmax(h)) if g is None else g; T=[]
        for k in range(3):
            e=[-h[k]]+([-h[k]+r*.2929] if seg>1 else [])+[-h[k]+r]; e+=[-h[k]+r+ins] if ins and h[k]-r-ins>ins*.3 else []; T.append(np.array(e+[-x for x in e[::-1]]))
        V,Q,N,U,C,W=[],[],[],[],[],[]; o=0; ru=s.g.random()*3. if u0 is None else u0; rv=s.g.random()*3. if v0 is None else v0; b=h-r; wide=max((k for k in range(3) if k!=g),key=lambda k:-h[k])
        for k in range(3):
            i,j=(k+1)%3,(k+2)%3; A,B=np.meshgrid(T[i],T[j],indexing='ij'); ni,nj=A.shape
            for sg in(1.,-1.):
                p=np.zeros((ni*nj,3)); p[:,k]=sg*h[k]; p[:,i]=A.ravel(); p[:,j]=B.ravel(); q0=np.clip(p,-b,b); nn=unit(p-q0); V.append(q0+nn*r); N.append(nn)
                ed=(np.abs(p[:,i])>b[i]+1e-9)|(np.abs(p[:,j])>b[j]+1e-9); at=(np.abs(np.abs(p[:,i])-b[i])<1e-9)|(np.abs(np.abs(p[:,j])-b[j])<1e-9); C.append(np.where(ed,.5+.5*ce,np.where(at,.5+(.36*ce if ins else .0),.5)))
                if k!=g: ot=3-k-g; u=p[:,g]+ru; vv=p[:,ot]+rv+(0. if k==wide or v0 is not None else .031*(k+1)*sg)
                else: u=p[:,i]*.22+ru; vv=p[:,j]+rv
                U.append(np.stack([u,vv],1)); f=(np.arange(ni-1)[:,None]*nj+np.arange(nj-1)).ravel(); f=np.stack([f,f+nj,f+nj+1,f+1],1); Q.append((f if sg>0 else f[:,::-1])+o); o+=ni*nj
        v,n=np.concatenate(V),np.concatenate(N)
        if R is not None: v,n=v@np.asarray(R).T,n@np.asarray(R).T
        return s.add(v+np.asarray(c,float),np.concatenate(Q),n,np.concatenate(U),m,a,np.concatenate(C),w,tc)
    def between(s,lo,hi,**k): lo,hi=np.minimum(lo,hi),np.maximum(lo,hi); return s.box((lo+hi)/2,hi-lo,**k)
    def sweep(s,prof,P,up=(0,0,1),m=0,a=None,cap=.001,w=0.,turn=None,u0=None,v0=None,close=False,size=None,open_=False):
        """a profile (what fil gives) led along the points P. cap: ends closed with an edge this round, None = open. turn: extra turn in degrees at every point"""
        Q,N,C=prof; P=np.asarray(P,float); k=len(P); T=np.gradient(P,axis=0) if not close else np.roll(P,-1,0)-np.roll(P,1,0)
        if not close and k>2:
            sg=unit(np.diff(P,axis=0)); T=np.concatenate([sg[:1],unit(sg[:-1]+sg[1:]),sg[-1:]])
        T=unit(T); u=np.asarray(up,float); u=u[0] if u.ndim==2 else u; u=unit(u-T[0]*(u@T[0])); X=[]
        for i,t in enumerate(T):
            if i and turn is None and np.ndim(up)==1: u=unit(u-t*(u@t))
            elif np.ndim(up)==2: u=unit(up[i]-t*(up[i]@t))
            z=u if turn is None else rot(t,turn[i])@unit(np.asarray(up,float)-t*(np.asarray(up,float)@t)); X.append((np.cross(t,z),z))
        lat=np.array([x[0] for x in X]); upv=np.array([x[1] for x in X]); Z=np.ones(k) if size is None else np.broadcast_to(size,(k,)); st=np.ones(k)
        if not close and k>2: sg=unit(np.diff(P,axis=0)); st[1:-1]=1/np.maximum(np.sqrt((1+(sg[:-1]*sg[1:]).sum(1))/2),.5)
        # miter: stretch the profile in the plane of the bend
        V=P[:,None]+(lat[:,None]*Q[None,:,:1]+upv[:,None]*Q[None,:,1:])*Z[:,None,None]
        if not close and k>2:
            bd=np.zeros((k,3)); bd[1:-1]=unit(sg[1:]-sg[:-1]); on=np.zeros(k,bool); on[1:-1]=np.linalg.norm(sg[1:]-sg[:-1],axis=1)>1e-6; off=V-P[:,None]; al=(off*bd[:,None]).sum(-1,keepdims=True)*bd[:,None]; V=np.where(on[:,None,None],P[:,None]+off+al*(st[:,None,None]-1),V)
        NN=unit(lat[:,None]*N[None,:,:1]+upv[:,None]*N[None,:,1:]); w_=len(Q); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; per=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.concatenate([Q,Q[:1]]),axis=0),axis=1))]; ru=s.g.random()*3 if u0 is None else u0; rv=s.g.random()*3 if v0 is None else v0; O=[(V,NN,d)]
        ww=w_ if not open_ else w_-1
        if cap is not None and not close:                                                # the last millimetres bend inwards
            i0=V[0]+T[0]*cap; i1=V[-1]-T[-1]*cap; V=np.concatenate([i0[None],V[1:-1],i1[None]]) if k>2 else np.stack([i0,i1])
        n_=k if not close else k+1; r_=np.arange((n_-1)*ww); r,c=divmod(r_,ww); r2,c2=(r+1)%k,(c+1)%w_; q=np.stack([r*w_+c2,r*w_+c,r2*w_+c,r2*w_+c2],1); uu=np.stack([np.stack([ru+(np.r_[d,d[-1]+.01] if close else d)[rr],rv+per[cc]],1) for rr,cc in((r,c+1),(r,c),(r+1,c),(r+1,c+1))],1)
        ok=np.linalg.norm(Q[c2]-Q[c],axis=1)>1e-9; a=s.g.random() if a is None else a; s.add(V.reshape(-1,3),q[ok],NN.reshape(-1,3),uu[ok],m,a,np.tile(C,k),w)
        if cap is not None and not close:
            sgn=1 if ((Q[:,0]*np.roll(Q[:,1],-1)-np.roll(Q[:,0],-1)*Q[:,1]).sum())>0 else -1; tri=ears(Q-N*cap*sgn)
            for e,t,p,l,z,ve in((0,-T[0],P[0],lat[0],upv[0],V[0]),(k-1,T[-1],P[-1],lat[-1],upv[-1],V[-1])):
                q2=Q-N*min(cap,.4*np.ptp(Q,axis=0).min())*sgn; v=p+(l*q2[:,:1]+z*q2[:,1:])*Z[e]; i=np.arange(w_); j=(i+1)%w_; b=np.stack([i,j,w_+j,w_+i],1); f=tri; b=b[:,::-1] if e else b; f=f if e==0 else f[:,::-1]
                s.add(np.concatenate([ve,v,v]),np.concatenate([b,np.concatenate([f,f[:,2:3]],1)+2*w_]) ,np.concatenate([NN[e],np.tile(t,(2*w_,1))]),np.concatenate([Q,q2,q2])*[.25,1]+[ru,rv],m,a,np.r_[C,np.full(2*w_,.5)],w)
        return s
    def bar(s,prof,p0,p1,up=(0,0,1),**k): return s.sweep(prof,[p0,p1],up,**k)
    def plate(s,poly,th,O=(0,0,0),X=(1,0,0),Y=(0,1,0),holes=(),r=.0012,cr=0.,hr=0.,m=0,a=None,w=0.,h=9.,g=0,seg=3,back=True):
        """a sheet cut out along a line (counter-clockwise in X,Y), its front at height th over O, with round edges; cr, hr: radius of the corners of the outline and of the holes"""
        O,X,Y=(np.asarray(q,float) for q in(O,X,Y)); X,Y=unit(X),unit(Y); Z=np.cross(X,Y); L=[fil(poly,cr,seg)]+[fil(np.asarray(q)[::1] if area(q)<0 else np.asarray(q)[::-1],hr,seg) for q in holes]; r=min(r,th*.45); ru,rv=s.g.random(2)*3; a=s.g.random() if a is None else a; ix=lambda q:q@np.array([[1.,0],[0,1]]) if g==0 else q[:,::-1]
        T=lambda q,z:O+q[:,:1]*X+q[:,1:]*Y+Z*z; tri=fill(*[q-n*r for q,n,_ in L],h=h)
        if isinstance(tri,tuple): pts,tri=tri
        else: pts=np.concatenate([q-n*r for q,n,_ in L])
        s.add(T(pts,th),tri,Z,ix(pts)+[ru,rv],m,a,.5,w)
        if back: s.add(T(pts,0),tri[:,::-1],-Z,ix(pts)+[ru,rv],m,a,.5,w)
        for q,n,c in L:
            k=len(q); i=np.arange(k); j=(i+1)%k; N3=n[:,:1]*X+n[:,1:]*Y; per=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.concatenate([q,q[:1]]),axis=0),axis=1))]; V=np.concatenate([T(q-n*r,0),T(q,r),T(q,th-r),T(q-n*r,th)]); M=np.concatenate([np.tile(-Z,(k,1)),N3,N3,np.tile(Z,(k,1))]); F=np.concatenate([np.stack([b*k+i,b*k+j,b*k+k+j,b*k+k+i],1) for b in range(3)]); U=np.concatenate([np.stack([np.stack([per[i]+ru,np.full(k,z0)+rv],1),np.stack([per[i+1]+ru,np.full(k,z0)+rv],1),np.stack([per[i+1]+ru,np.full(k,z1)+rv],1),np.stack([per[i]+ru,np.full(k,z1)+rv],1)],1) for z0,z1 in((0,r),(r,th-r),(th-r,th))]); s.add(V,F,M,U,m,a,np.r_[np.full(k,.5),np.maximum(c,.9),np.maximum(c,.9),np.full(k,.5)],w)
        return s
    # ---- round things
    def lathe(s,p0,d,prof,n=32,m=0,r=0.,a=None,w=0.,seg=3,x=None,uv=1.,ends=True,c=None,arc=None):
        """prof: (distance along d, radius), corners rounded by r. Begins and ends on the axis when the radius is 0"""
        R=frame(d,x); P,N,C=fil(prof,r,seg,False); N=-N; C=1-C; k=len(P); full=arc is None; t=np.linspace(0,2*np.pi,n+1) if full else np.radians(np.linspace(arc[0],arc[1],n+1)); cs=np.cos(t),np.sin(t)
        V=np.stack([P[:,1:]*cs[0],P[:,1:]*cs[1],np.broadcast_to(P[:,:1],(k,n+1))],-1); M=np.stack([N[:,1:]*cs[0],N[:,1:]*cs[1],np.broadcast_to(N[:,:1],(k,n+1))],-1); per=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; rm=max(P[:,1].max(),1e-4); U=np.stack([np.broadcast_to(t*rm,(k,n+1)),np.broadcast_to(per[:,None],(k,n+1))],-1)*uv+s.g.random(2)*2
        i=np.arange((k-1)*n); ro,b=divmod(i,n); w_=n+1; q=np.stack([ro*w_+b,ro*w_+b+1,(ro+1)*w_+b+1,(ro+1)*w_+b],1); keep=np.linalg.norm(P[ro+1]-P[ro],axis=1)>1e-9; q=q[keep]
        cc=np.repeat(C if c is None else np.interp(np.arange(k)/(k-1),np.linspace(0,1,len(c)),c),n+1); return s.add(V.reshape(-1,3)@R.T+np.asarray(p0,float),q,M.reshape(-1,3)@R.T,U.reshape(-1,2),m,a,cc,w)
    def cyl(s,p0,p1,r,n=24,r1=None,m=0,e=.001,a=None,w=0.,**k):
        p0,p1=np.asarray(p0,float),np.asarray(p1,float); L=np.linalg.norm(p1-p0); r1=r if r1 is None else r1; return s.lathe(p0,p1-p0,[(0,0),(0,r),(L,r1),(L,0)],n,m,min(e,L*.3,min(r,r1)*.5),a,w,2,**k)
    def tube(s,P,r,n=12,m=0,a=None,close=False,ends='round',w=0.,c=.5,up=None):
        """wire, pipe, hose: a circle led along the points; its uv runs along"""
        P=np.asarray(P,float); r=np.broadcast_to(np.asarray(r,float),(len(P),)).copy()
        if ends=='round' and not close:
            t0,t1=unit(P[0]-P[1]),unit(P[-1]-P[-2]); an=np.radians([80,50,25]); P=np.concatenate([[P[0]+t0*r[0]*math.sin(q) for q in an],P,[P[-1]+t1*r[-1]*math.sin(q) for q in an[::-1]]]); r=np.r_[[r[0]*math.cos(q) for q in an],r,[r[-1]*math.cos(q) for q in an[::-1]]]
        k=len(P)
        if close: T=np.roll(P,-1,0)-np.roll(P,1,0)
        else: T=np.gradient(P,axis=0)
        T=unit(T); u=np.asarray(up,float) if up is not None else np.array([0,0,1.] if abs(T[0][2])<.9 else [1.,0,0]); u=unit(np.cross(T[0],u)); t=np.linspace(0,2*np.pi,n+1); F=[]
        for d in T: u=unit(u-d*(u@d)); F.append((u,np.cross(d,u)))
        if close:                                                                        # the twist that is left is spread over the whole ring
            u0,v0=F[0]; u1=unit(F[-1][0]-T[0]*(F[-1][0]@T[0])); tw=math.atan2(u1@v0,u1@u0); F=[(p*math.cos(-tw*i/k)+q*math.sin(-tw*i/k),q*math.cos(-tw*i/k)-p*math.sin(-tw*i/k)) for i,(p,q) in enumerate(F)]
        A,B=np.array([f[0] for f in F]),np.array([f[1] for f in F]); M=A[:,None]*np.cos(t)[None,:,None]+B[:,None]*np.sin(t)[None,:,None]; V=P[:,None]+M*r[:,None,None]; d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; U=np.stack([np.broadcast_to(d[:,None],(k,n+1)),np.broadcast_to(t*r.max(),(k,n+1))],-1)+s.g.random(2)*2
        if close: V,M,U=np.concatenate([V,V[:1]]),np.concatenate([M,M[:1]]),np.concatenate([U,U[:1]+[d[-1],0]]); k+=1
        i=np.arange((k-1)*n); ro,b=divmod(i,n); w_=n+1; q=np.stack([ro*w_+b,ro*w_+b+1,(ro+1)*w_+b+1,(ro+1)*w_+b],1); s.add(V.reshape(-1,3),q,M.reshape(-1,3),U.reshape(-1,2),m,a,np.repeat(np.broadcast_to(c,(k,)),n+1),w)
        if ends=='flat' and not close:
            for p,d_,f in((P[0],-T[0],V[0]),(P[-1],T[-1],V[-1])): s.add(np.concatenate([f[:n],[p]]),[[i,(i+1)%n,n,n] if d_@T[-1]>0 else [(i+1)%n,i,n,n] for i in range(n)],d_,None,m,a,.5,w)
        return s
    def rod(s,p0,p1,r,n=12,m=0,**k): return s.tube([p0,p1],r,n,m,**k)
    def many(s,P,N,base,m=0,turn=True,size=1.,x=None,a=None,w=0.):
        """the same small thing (rivet, screw, bolt: a kit that looks along z) at many points"""
        P=np.asarray(P,float).reshape(-1,3); N=np.broadcast_to(np.asarray(N,float),P.shape); v=np.concatenate([l[0] for l in base.L]); q=np.concatenate([l[1] for l in base.L]); n=np.concatenate([l[2] for l in base.L]); uv=np.concatenate([l[3] for l in base.L]); bm=np.concatenate([l[4] for l in base.L]); c=np.concatenate([l[6] for l in base.L]); k=len(P); F=[]
        for i,d in enumerate(N): R=frame(d,x); F.append(R@rot((0,0,1),s.g.random()*360) if turn else R)
        F=np.array(F); sz=np.broadcast_to(size,(k,)) if np.ndim(size) else np.full(k,size); V=np.einsum('kij,vj->kvi',F,v)*sz[:,None,None]+P[:,None]; M=np.einsum('kij,vj->kvi',F,n); Q=(q[None]+np.arange(k)[:,None,None]*len(v)); return s.add(V.reshape(-1,3),Q.reshape(-1,4),M.reshape(-1,3),np.tile(uv,(k,1,1)),np.tile(bm+m,k),np.repeat(s.g.random(k) if a is None else np.full(k,a),len(v)),np.tile(c,k),w)
    def skin(s,F,outer,holes=(),h=.05,m=0,a=None,c=.5,w=0.,off=0.,flip=False,uv=None):
        """a thin curved sheet with holes: F(points u,v) gives places and normals"""
        v,f=fill(outer,*holes,h=h); p,n=F(v); n=-n if flip else n; return s.add(p+n*off,f[:,::-1] if flip else f,n,v if uv is None else uv(v),m,a,c,w)
    def text(s,vf,F,m=0,a=0.,w=0.,off=.0006):
        """flat letters (v,f from text2d) laid on a surface: F(points) gives places and normals"""
        v,f=vf[:2]; p,n=F(np.asarray(v,float)); return s.add(p+n*off,f,n,np.asarray(v,float),m,a,.5,w)
    def grid(s,X,uv=None,m=0,a=None,c=.5,w=0.,flip=False,n=None,close=False,tc=None):
        """a curved sheet from a grid of points"""
        X=np.asarray(X,float); r,k=X.shape[:2]; i=np.arange((r-1)*(k-1)); ro,b=divmod(i,k-1); f=ro*k+b; q=np.stack([f,f+1,f+k+1,f+k],1); q=q[:,::-1] if flip else q
        if uv is None: du=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X[r//2],axis=0),axis=1))]; dv=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X[:,k//2],axis=0),axis=1))]; uv=np.stack(np.meshgrid(du,dv),-1)+s.g.random(2)*2
        return s.add(X.reshape(-1,3),q,n,np.asarray(uv,float).reshape(-1,2),m,a,np.ravel(c) if np.ndim(c) else c,np.ravel(w) if np.ndim(w) else w,None if tc is None else np.asarray(tc,float).reshape(-1,3))
    def arrays(s):
        c=lambda i:np.concatenate([l[i] for l in s.L]); tc=None
        if any(l[8] is not None for l in s.L): tc=np.concatenate([np.zeros((len(l[1]),4,3)) if l[8] is None else l[8] for l in s.L])
        return dict(v=c(0),q=c(1),n=c(2),uv=c(3),m=c(4).astype(np.int32),a=c(5),c=c(6),w=c(7),tc=tc)
def area(P): P=np.asarray(P,float); return ((P[:,0]*np.roll(P[:,1],-1)-np.roll(P[:,0],-1)*P[:,1]).sum())/2
def fill(P,*holes,h=9.):
    """triangles that fill a line with holes; with a small h points are spread inside too: then (points, triangles)"""
    from mathutils.geometry import delaunay_2d_cdt; from mathutils import Vector; L=[np.asarray(q,float) for q in(P,*holes)]; E=[]; n=0
    for q in L: k=len(q); E+=[(n+i,n+(i+1)%k) for i in range(k)]; n+=k
    A=np.concatenate(L); g=np.zeros((0,2)); ins=lambda p,x:inside(p,x)
    if h<5: lo,hi=A.min(0),A.max(0); X,Y=np.meshgrid(np.arange(lo[0]+h/2,hi[0],h),np.arange(lo[1]+h/2,hi[1],h)); g=np.stack([X.ravel(),Y.ravel()],1); from scipy.spatial import cKDTree; d,_=cKDTree(dens(L,h/2)).query(g); g=g[(d>h*.4)&ins(L[0],g)]; [g:=g[~ins(q,g)] for q in L[1:]]
    V=np.concatenate([A,g]); r=delaunay_2d_cdt([Vector(p) for p in V],E,[],0,1e-7); v=np.array([tuple(p) for p in r[0]]); f=np.array(r[2]); o=np.array([x[0] if x else i for i,x in enumerate(r[3])]) if len(v)!=len(V) else None; e1,e2=v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]; z=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]; f[z<0]=f[z<0][:,::-1]; f=f[np.abs(z)>1e-13]; c=v[f].mean(1); k=ins(L[0],c)
    for q in L[1:]: k&=~ins(q,c)
    f=f[k]
    return (v,f) if h<5 or len(v)!=len(A) else f
def dens(L,h):
    O=[]
    for q in L:
        for a,b in zip(q,np.roll(q,-1,0)): k=max(int(np.linalg.norm(b-a)/h),1); O.append(a+(b-a)*np.arange(k)[:,None]/k)
    return np.concatenate(O)
def inside(P,X):
    x,y=X[:,0],X[:,1]; r=np.zeros(len(X),bool); b=np.roll(P,1,0)
    for (xi,yi),(xj,yj) in zip(P,b):
        if yi==yj: continue
        r^=((yi>y)!=(yj>y))&(x<(xj-xi)*(y-yi)/(yj-yi)+xi)
    return r
# ---- small things that are used a thousand times, looking along z, standing on z=0
def rivet(r=.006,h=.0032,n=9,m=0): k=MK(3); a=np.radians([0,28,55,78]); k.lathe((0,0,0),(0,0,1),[(-.0004,r*1.02)]+[(h*math.sin(q),r*math.cos(q)) for q in a]+[(h,0)],n,m,c=[0.,.25,.5,.75,.95,1.]); return k
def bolt(r=.010,h=.007,m=0,washer=True,thread=.006):
    """hexagon head or nut; r: half the width over the corners"""
    k=MK(4); z=0.
    if washer: k.lathe((0,0,0),(0,0,1),[(0,r*1.28),(.0018,r*1.28),(.0018,0)],16,m,.0005,c=[.1,.6,.5]); z=.0018
    for i in range(6):
        a,b=math.radians(60*i),math.radians(60*i+60); nn=(math.cos((a+b)/2),math.sin((a+b)/2),0); p=lambda q,rr,zz:(rr*math.cos(q),rr*math.sin(q),zz); k.add([p(a,r,z),p(b,r,z),p(b,r,z+h*.86),p((a+b)/2,r*.985,z+h*.93),p(a,r,z+h*.86)],[[0,1,2,4],[2,3,4,4]],nn,None,m,None,[.15,.15,.9,.9,.9]); k.add([p(a,r,z+h*.86),p((a+b)/2,r*.985,z+h*.93),p(b,r,z+h*.86),p(b,r*.80,z+h),p(a,r*.80,z+h)],[[0,1,4,4],[1,2,3,4]],unit((nn[0]*.4,nn[1]*.4,1)),None,m,None,.9)
    k.add([(r*.80*math.cos(math.radians(60*i)),r*.80*math.sin(math.radians(60*i)),z+h) for i in range(6)],[[0,1,2,3],[0,3,4,5]],(0,0,1),None,m,None,.6)
    if thread: k.lathe((0,0,z+h),(0,0,1),[(-.001,r*.52),(thread,r*.52),(thread,0)],12,m,.001)
    return k
def screw(r=.0045,m=0):
    """countersunk slotted screw, flush with its board"""
    k=MK(5); s_=r*.17; h=.0004; k.lathe((0,0,0),(0,0,1),[(-.0006,r),(h,r*.93)],14,m,c=[0,.8]); k.add([(r*.93*math.cos(t),r*.93*math.sin(t),h-.0009) for t in np.arange(14)*2*np.pi/14],[[0,i,i+1,i+1] for i in range(1,13)],(0,0,1),None,m,None,0.)
    for g in(1,-1):
        t=np.linspace(math.asin(s_/(r*.93)),math.pi-math.asin(s_/(r*.93)),9); P=[(r*.93*math.cos(q),g*r*.93*math.sin(q),h) for q in t]; k.add(P,[[0,i,i+1,i+1] if g>0 else [0,i+1,i,i] for i in range(1,8)],(0,0,1),None,m,None,.8); a,b=P[-1],P[0]; k.add([a,b,(b[0],b[1],h-.0009),(a[0],a[1],h-.0009)],[[0,1,2,3] if g>0 else [1,0,3,2]],(0,-g,0),None,m,None,.1)
    return k
# ---- into Blender
def put(coll,name,K,mats,sharp=38):
    """a kit as an object with all its layers: a, cav, wet, tc and UVMap"""
    import bpy
    if not K.L: return None
    d=K.arrays(); v,q=d['v'].astype(np.float32),d['q']; tri=q[:,3]==q[:,2]; cnt=np.where(tri,3,4).astype(np.int32); keep=np.ones(q.shape,bool); keep[tri,3]=False; lp=q[keep].astype(np.int32); me=bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co',v.ravel()); me.loops.add(len(lp)); me.loops.foreach_set('vertex_index',lp); me.polygons.add(len(q)); me.polygons.foreach_set('loop_start',np.r_[0,np.cumsum(cnt)[:-1]].astype(np.int32)); used=np.unique(d['m']); me.polygons.foreach_set('material_index',np.searchsorted(used,d['m']).astype(np.int32)); me.update(calc_edges=True)
    for k,n in(('a','a'),('c','cav'),('w','wet')): at=me.attributes.new(n,'FLOAT','POINT'); at.data.foreach_set('value',d[k].astype(np.float32))
    me.uv_layers.new(name='UVMap').uv.foreach_set('vector',d['uv'][keep].astype(np.float32).ravel())
    if d['tc'] is None and any(mats[i].name in('mail_board','mail_canvas','mail_crate') for i in used): d['tc']=np.zeros((*q.shape,3))        # their picture is empty at its border
    if d['tc'] is not None: at=me.attributes.new('tc','FLOAT_VECTOR','CORNER'); at.data.foreach_set('vector',d['tc'][keep].astype(np.float32).ravel())
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp)); n=d['n'][lp]; z=np.linalg.norm(n,axis=1)<.5
    if z.all(): pass
    else:
        if z.any(): cn=np.zeros(len(lp)*3,np.float32); me.corner_normals.foreach_get('vector',cn); n=np.where(z[:,None],cn.reshape(-1,3),n)
        me.normals_split_custom_set(n.astype(np.float32).tolist())
    bad=me.validate(verbose=False); [me.materials.append(mats[i]) for i in used]; o=bpy.data.objects.new(name,me); coll.objects.link(o); return o
