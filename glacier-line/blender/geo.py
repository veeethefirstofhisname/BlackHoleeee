"""small modelling kit: collects vertices, faces (quads/tris as separate lists), material numbers"""
import os,numpy as np
LIGHT=bool(os.environ.get('LIGHT'))                                                     # plain edges and fewer sides, for the models that go to a game engine
class Kit:
    def __init__(s): s.V=[];s.Q=[];s.QM=[];s.n=0;s.A=[];s.cur=0;s.val=0.;s.U=[]
    def add(s,v,q,m=None,a=None,uv=None):
        v=np.asarray(v,float).reshape(-1,3); q=np.asarray(q,int); 
        if q.shape[1]==3: q=np.concatenate([q,q[:,2:3]],1)
        s.V.append(v);s.Q.append(q+s.n);s.QM.append(np.full(len(q),s.cur if m is None else m));s.A.append(np.full(len(v),s.val if a is None else a) if np.ndim(a)==0 else np.asarray(a,float));s.n+=len(v); return s
    def box(s,c,size,R=None,bev=0.,m=None,a=None):
        h=np.asarray(size,float)/2; b=0. if LIGHT else min(bev,h.min()*.98)
        if b<=0:
            v=np.array([[x,y,z] for z in(-1,1) for y in(-1,1) for x in(-1,1)],float)*h; q=[[0,2,3,1],[4,5,7,6],[0,1,5,4],[2,6,7,3],[0,4,6,2],[1,3,7,5]]
        else:
            v=[];
            for z in(-1,1):
                for y in(-1,1):
                    for x in(-1,1): v+= [[x*h[0],y*(h[1]-b),z*(h[2]-b)],[x*(h[0]-b),y*h[1],z*(h[2]-b)],[x*(h[0]-b),y*(h[1]-b),z*h[2]]]
            v=np.array(v,float); i=lambda x,y,z,k:((z*2+y)*2+x)*3+k
            q=[[i(0,0,0,0),i(0,0,1,0),i(0,1,1,0),i(0,1,0,0)],[i(1,0,0,0),i(1,1,0,0),i(1,1,1,0),i(1,0,1,0)],[i(0,0,0,1),i(1,0,0,1),i(1,0,1,1),i(0,0,1,1)],[i(0,1,0,1),i(0,1,1,1),i(1,1,1,1),i(1,1,0,1)],[i(0,0,0,2),i(0,1,0,2),i(1,1,0,2),i(1,0,0,2)],[i(0,0,1,2),i(1,0,1,2),i(1,1,1,2),i(0,1,1,2)]]
            for y in(0,1):
                for z in(0,1): e=[i(0,y,z,1),i(1,y,z,1),i(1,y,z,2),i(0,y,z,2)]; q.append(e if (y==z) else e[::-1])
            for x in(0,1):
                for z in(0,1): e=[i(x,0,z,0),i(x,1,z,0),i(x,1,z,2),i(x,0,z,2)]; q.append(e if (x!=z) else e[::-1])
            for x in(0,1):
                for y in(0,1): e=[i(x,y,0,0),i(x,y,1,0),i(x,y,1,1),i(x,y,0,1)]; q.append(e if (x==y) else e[::-1])
            for x in(0,1):
                for y in(0,1):
                    for z in(0,1): t=[i(x,y,z,0),i(x,y,z,1),i(x,y,z,2)]; t=t if (x+y+z)%2 else t[::-1]; q.append(t+[t[-1]])
        v=np.asarray(v,float); 
        if R is not None: v=v@np.asarray(R).T
        return s.add(v+np.asarray(c),q,m,a)
    def cyl(s,p0,p1,r,n=12,r1=None,cap=True,m=None,a=None):
        if LIGHT: n=max(6,n//2)
        p0,p1=np.asarray(p0,float),np.asarray(p1,float); d=p1-p0; L=np.linalg.norm(d); d=d/L; u=np.cross(d,[0,0,1] if abs(d[2])<.9 else [1,0,0]); u/=np.linalg.norm(u); w=np.cross(d,u); t=np.arange(n)*2*np.pi/n; c=np.cos(t)[:,None]*u+np.sin(t)[:,None]*w; r1=r if r1 is None else r1
        v=np.concatenate([p0+c*r,p1+c*r1]); k=np.arange(n); q=[np.stack([k,(k+1)%n,n+(k+1)%n,n+k],1)]
        if cap: 
            v=np.concatenate([v,v,[p0],[p1]]); q.append(np.stack([2*n+(k+1)%n,2*n+k,np.full(n,4*n),np.full(n,4*n)],1)); q.append(np.stack([3*n+k,3*n+(k+1)%n,np.full(n,4*n+1),np.full(n,4*n+1)],1))
        return s.add(v,np.concatenate(q),m,a)
    def tube(s,P,r,n=8,m=None,a=None,close=False,cap=True):
        if LIGHT and n>4: n=max(4,n//2)
        P=np.asarray(P,float); T=np.gradient(P,axis=0) if not close else np.roll(P,-1,0)-np.roll(P,1,0); T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-12; u=np.cross(T[0],[0,0,1] if abs(T[0][2])<.9 else [1,0,0]); u/=np.linalg.norm(u); t=np.arange(n)*2*np.pi/n; V=[]; r=np.broadcast_to(r,len(P))
        for p,d,rr in zip(P,T,r): u=u-d*(u@d); u/=np.linalg.norm(u); w=np.cross(d,u); V.append(p+(np.cos(t)[:,None]*u+np.sin(t)[:,None]*w)*rr)
        k=len(P); i=np.arange((k if close else k-1)*n); a0,b=divmod(i,n); a1=(a0+1)%k; q=np.stack([a0*n+b,a0*n+(b+1)%n,a1*n+(b+1)%n,a1*n+b],1); v=np.concatenate(V)
        if cap and not close: v=np.concatenate([v,[P[0]],[P[-1]]]); j=np.arange(n); q=np.concatenate([q,np.stack([(j+1)%n,j,np.full(n,k*n),np.full(n,k*n)],1),np.stack([(k-1)*n+j,(k-1)*n+(j+1)%n,np.full(n,k*n+1),np.full(n,k*n+1)],1)])
        return s.add(v,q,m,a)
    def grid(s,X,m=None,a=None,flip=False):
        ny,nx=X.shape[:2]; i=np.arange((ny-1)*(nx-1)); r,c=divmod(i,nx-1); f=r*nx+c; q=np.stack([f,f+1,f+nx+1,f+nx],1); return s.add(X.reshape(-1,3),q[:,::-1] if flip else q,m,None if a is None else np.ravel(a))
    def sweep(s,prof,frames,m=None,a=None,close=True,cap=True):
        """prof (k,2) lateral/up; frames = list of (point, lateral, up)"""
        prof=np.asarray(prof,float); P=np.array([f[0] for f in frames]);X=np.array([f[1] for f in frames]);Z=np.array([f[2] for f in frames]); V=P[:,None]+X[:,None]*prof[None,:,0:1]+Z[:,None]*prof[None,:,1:2]; n,k=V.shape[:2]; kk=k if close else k-1
        i=np.arange((n-1)*kk); r,c=divmod(i,kk); q=np.stack([r*k+c,r*k+(c+1)%k,(r+1)*k+(c+1)%k,(r+1)*k+c],1); v=V.reshape(-1,3); aa=None if a is None else np.tile(np.asarray(a,float),n); s.add(v,q,m,aa)
        return s
    def lathe(s,p0,d,prof,n=24,m=None,a=None):
        """prof (k,2): distance along d, radius"""
        d=np.asarray(d,float); d/=np.linalg.norm(d); u=np.cross(d,[0,0,1] if abs(d[2])<.9 else [1,0,0]); u/=np.linalg.norm(u); w=np.cross(d,u); t=np.arange(n)*2*np.pi/n; c=np.cos(t)[:,None]*u+np.sin(t)[:,None]*w; V=np.array([np.asarray(p0)+d*x+c*r for x,r in prof]); k=len(prof); i=np.arange((k-1)*n); r,b=divmod(i,n); return s.add(V.reshape(-1,3),np.stack([r*n+b,r*n+(b+1)%n,(r+1)*n+(b+1)%n,(r+1)*n+b],1),m,a)
    def xform(s,k,R,t):
        """copy another kit in, turned and moved"""
        for v,q,qm,a in zip(k.V,k.Q,k.QM,k.A): pass
        v=np.concatenate(k.V)@np.asarray(R).T+np.asarray(t); s.V.append(v); s.Q.append(np.concatenate(k.Q)+s.n); s.QM.append(np.concatenate(k.QM)); s.A.append(np.concatenate(k.A)); s.n+=len(v); return s
    def arrays(s): return dict(v=np.concatenate(s.V).astype(np.float32),q=np.concatenate(s.Q).astype(np.int32),m=np.concatenate(s.QM).astype(np.int32),a=np.concatenate(s.A).astype(np.float32))
def save(path,**kits): np.savez(path,**{f'{k}_{q}':v for k,kit in kits.items() for q,v in kit.arrays().items()})
