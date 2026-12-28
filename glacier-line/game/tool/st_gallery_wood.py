"""old mine wood for the package gallery: round posts, hewn beams, split poles and planks with their grain along the piece, end grain, cracks and rot. Collects parts; arrays() gives points, faces, picture places per corner and the layers a tone cr wet cav"""
from st_gallery_base import *
class Wood:
    def __init__(s,seed=1): s.g=np.random.default_rng(seed); s.V=[]; s.Q=[]; s.U=[]; s.L=[]; s.n=0
    def _loft(s,S,um,vm,L):
        """sections (n,k,3); um: k+1 places across, vm: n places along, L (n,k,5)"""
        n,k=S.shape[:2]; i=np.arange((n-1)*k); r,c=divmod(i,k); d=(c+1)%k; q=np.stack([r*k+c,r*k+d,(r+1)*k+d,(r+1)*k+c],1); u=np.stack([np.stack([um[c],vm[r]],1),np.stack([um[c+1],vm[r]],1),np.stack([um[c+1],vm[r+1]],1),np.stack([um[c],vm[r+1]],1)],1); Q,U=[q],[u]
        for e,rev in((0,False),(n-1,True)):
            m=S[e].mean(0); V=np.concatenate([m+(S[e]-m)*.965,m+(S[e]-m)*.5,m[None]]); a=s.n+n*k if e==0 else s.n+n*k+2*k+1; o=s.n+e*k; j=np.arange(k); l=(j+1)%k; T=(S[1]-S[0]).mean(0) if e==0 else (S[-2]-S[-1]).mean(0); V=V+T/np.linalg.norm(T)*np.r_[np.full(k,-.004),np.full(k+1,-.004)][:,None]; ax=S[e][0]-m; ax/=np.linalg.norm(ax); ay=np.cross(T/np.linalg.norm(T),ax); pl=lambda P:np.stack([(P-m)@ax+um[0],(P-m)@ay+vm[e]],-1)
            for A_,B_,PA,PB in((o,a,S[e],V[:k]),(a,a+k,V[:k],V[k:2*k])): f=np.stack([A_+j,A_+l,B_+l,B_+j],1); w=np.stack([pl(PA[j]),pl(PA[l]),pl(PB[l]),pl(PB[j])],1); Q.append((f if rev else f[:,::-1])-s.n); U.append(w if rev else w[:,::-1])
            f=np.stack([a+k+j,a+k+l,np.full(k,a+2*k),np.full(k,a+2*k)],1); w=np.stack([pl(V[k+j]),pl(V[k+l]),pl(V[[-1]*k]),pl(V[[-1]*k])],1); f2=f if rev else f[:,[1,0,2,3]]; Q.append(f2-s.n); U.append(w if rev else w[:,[1,0,2,3]]); s_=V; L_=np.repeat(L[e].mean(0)[None],2*k+1,0); L_[:,2]=np.maximum(L_[:,2],.42)
            if e==0: V0,L0=s_,L_
            else: V1,L1=s_,L_
        s.V.append(np.concatenate([S.reshape(-1,3),V0,V1])); s.Q.append(np.concatenate(Q)+s.n); s.U.append(np.concatenate(U)); s.L.append(np.concatenate([L.reshape(-1,5),L0,L1])); s.n+=n*k+2*(2*k+1); return s
    def _axes(s,a,b,up):
        t=(b-a)/np.linalg.norm(b-a); u=np.asarray(up,float) if up is not None else (Z3 if abs(t[2])<.9 else np.array([1.,0,0])); x=np.cross(t,u); x/=np.linalg.norm(x); return t,x,np.cross(x,t)
    def lay(s,P,a,tone,wet,mould): f=lambda sc,sd,z=1.:fbm(P[:,0],P[:,1],P[:,2]*z,scale=sc,oct=3,seed=sd); n=len(P); return np.stack([np.full(n,a),np.clip(tone+.6*f(.8,401),0,1),np.clip(.8*f(.5,402)-.12,0,.8),np.clip(wet+.6*f(1.1,403,.4),0,1),np.clip(mould+.9*f(.45,404),0,1)],1)
    def log(s,a,b,r0,r1=None,k=22,bend=.012,hew=0.,tone=.35,wet=.3,mould=0.,step=.13):
        """a trunk, thicker at a. hew: how flat its sides are"""
        g=s.g; a,b=np.asarray(a,float),np.asarray(b,float); r1=r0*.9 if r1 is None else r1; t,x,y=s._axes(a,b,None); l=np.linalg.norm(b-a); n=max(int(l/step),2)+1; v=np.linspace(0,l,n); w=np.linspace(0,2*np.pi,k+1); c0=g.uniform(0,2*np.pi); B_=np.sin(np.pi*v/l)*bend*l*g.uniform(-1,1); o=g.uniform(0,90); R=np.empty((n,k)); W,V_=np.meshgrid(w[:-1],v); q=np.stack([np.cos(W)*.3+o,np.sin(W)*.3,V_],-1).reshape(-1,3); no=fbm(q[:,0],q[:,1],q[:,2]*.35,scale=.17,oct=3,seed=411).reshape(n,k); lo=fbm(q[:,0],q[:,1],q[:,2],scale=.5,oct=2,seed=412).reshape(n,k); R=(r0+(r1-r0)*v/l)[:,None]*(1+.10*no+.10*lo)
        for _ in range(g.integers(1,4)): kv,kw=g.uniform(.2,max(l-.2,.3)),g.uniform(0,2*np.pi); dw=(W-kw+np.pi)%(2*np.pi)-np.pi; R+=.013*np.exp(-((V_-kv)/.045)**2-(dw*r0/.04)**2)                # knots
        cr=g.uniform(0,2*np.pi); dw=np.abs((W-cr-.25*np.sin(V_*1.3+o)+np.pi)%(2*np.pi)-np.pi); R-=.010*np.exp(-(dw*r0/.006)**2)*(fbm(V_.ravel()*1.,V_.ravel()*0+o,0*V_.ravel(),scale=.6,oct=2,seed=413).reshape(n,k)>-.15)
        if hew: R=np.minimum(R,(r0*(1-.16*hew))/np.maximum(np.abs(np.cos((W-c0+np.pi/4)%(np.pi/2)-np.pi/4)),.72))
        S=a+t*V_[...,None]+x*((np.cos(W)*R+B_[:,None])[...,None])+y*((np.sin(W)*R)[...,None]); L=s.lay(S.reshape(-1,3),np.clip(g.normal(.5,.22),0,1),tone,wet,mould).reshape(n,k,5); return s._loft(S,w*r0+g.uniform(0,5),v+g.uniform(0,5),L)
    def beam(s,a,b,w,h,up=None,cham=.006,rough=1.,tone=.35,wet=.3,mould=0.,step=.16,warp=0.,split=0.):
        """a hewn beam or a plank: w across, h thick along up"""
        g=s.g; a,b=np.asarray(a,float),np.asarray(b,float); t,x,y=s._axes(a,b,up); l=np.linalg.norm(b-a); n=max(int(l/step),2)+1; v=np.linspace(0,l,n); c=min(cham,h*.3,w*.3); X=np.array([-w/2+c,0,w/2-c,w/2,w/2,w/2-c,0,-w/2+c,-w/2,-w/2]); Y=np.array([-h/2]*3+[-h/2+c,h/2-c]+[h/2]*3+[h/2-c,-h/2+c]); k=len(X); um=np.r_[0,np.cumsum(np.hypot(*(np.diff(np.r_[X,X[0]]),np.diff(np.r_[Y,Y[0]]))))]; o=g.uniform(0,90); V_=np.repeat(v[:,None],k,1); q=np.stack([np.tile(X,(n,1))*1.,np.tile(Y,(n,1))+o,V_*.4],-1).reshape(-1,3); n1=fbm(q[:,0],q[:,1],q[:,2],scale=.11,oct=3,seed=421).reshape(n,k); n2=fbm(q[:,0]+7,q[:,1],q[:,2],scale=.11,oct=3,seed=422).reshape(n,k); bx=np.sin(np.pi*v/l)[:,None]*l*g.normal(0,.0035); tw=g.normal(0,.03)*(v/l-.5)[:,None]; XX=np.tile(X,(n,1))*(1+.05*n1*rough)+bx; YY=np.tile(Y,(n,1))+.10*h*n2*rough+warp*np.sin(np.pi*v/l)[:,None]+tw*XX
        ve=v[:,None]+np.where((v==0)[:,None],split*np.abs(n1),0)*-1+np.where((v==l)[:,None],split*np.abs(n2),0); S=a+t*ve[...,None]+x*XX[...,None]+y*YY[...,None]; L=s.lay(S.reshape(-1,3),np.clip(g.normal(.5,.24),0,1),tone,wet,mould).reshape(n,k,5); return s._loft(S,um+g.uniform(0,5),v+g.uniform(0,5),L)
    def arrays(s): return np.concatenate(s.V),np.concatenate(s.Q),np.concatenate(s.U),np.concatenate(s.L)
    def moved(s,f): """all points through a function"""; s.V=[f(v) for v in s.V]; return s
