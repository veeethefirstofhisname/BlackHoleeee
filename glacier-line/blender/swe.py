"""water that really flows: shallow water equations over a stony bed (central upwind scheme, second order)"""
import numpy as np, numba as nb
G_=9.81
@nb.njit(fastmath=True,inline='always')
def mm(a,b,c):
    if a>0 and b>0 and c>0: return min(a,b,c)
    if a<0 and b<0 and c<0: return max(a,b,c)
    return 0.
@nb.njit(fastmath=True,inline='always')
def vel(h,q): h4=h*h*h*h; return 1.41421356*h*q/np.sqrt(h4+max(h4,1e-6))
@nb.njit(parallel=True,fastmath=True)
def rhs(w,p,q,B,Bx,By,dx,R0,R1,R2,TH):
    """B centre, Bx[i,j] = bed at the face between i-1 and i, By[i,j] = between j-1 and j"""
    n,m=w.shape; am=np.zeros(n)
    FX=np.empty((n+1,m,3)); FY=np.empty((n,m+1,3))
    for i in nb.prange(1,n):
        for j in range(m):
            # left cell i-1, right cell i
            i0,i1=i-1,i; a=max(i0-1,0); b=min(i1+1,n-1)
            sl=mm(TH*(w[i0,j]-w[a,j]),.5*(w[i1,j]-w[a,j]),TH*(w[i1,j]-w[i0,j])); sr=mm(TH*(w[i1,j]-w[i0,j]),.5*(w[b,j]-w[i0,j]),TH*(w[b,j]-w[i1,j]))
            wl=w[i0,j]+.5*sl; wr=w[i1,j]-.5*sr; Bf=Bx[i,j]; Bl=Bx[i0,j] if i0>0 else B[i0,j]; Br=Bx[i1+1,j] if i1+1<n else B[i1,j]
            if wl<Bf: wl=Bf
            elif 2*w[i0,j]-wl<Bl: wl=2*w[i0,j]-Bl
            if wr<Bf: wr=Bf
            elif 2*w[i1,j]-wr<Br: wr=2*w[i1,j]-Br
            hl=max(wl-Bf,0.); hr=max(wr-Bf,0.)
            pl=p[i0,j]+.5*mm(TH*(p[i0,j]-p[a,j]),.5*(p[i1,j]-p[a,j]),TH*(p[i1,j]-p[i0,j])); pr=p[i1,j]-.5*mm(TH*(p[i1,j]-p[i0,j]),.5*(p[b,j]-p[i0,j]),TH*(p[b,j]-p[i1,j]))
            ql=q[i0,j]+.5*mm(TH*(q[i0,j]-q[a,j]),.5*(q[i1,j]-q[a,j]),TH*(q[i1,j]-q[i0,j])); qr=q[i1,j]-.5*mm(TH*(q[i1,j]-q[i0,j]),.5*(q[b,j]-q[i0,j]),TH*(q[b,j]-q[i1,j]))
            ul=vel(hl,pl); ur=vel(hr,pr); vl=vel(hl,ql); vr=vel(hr,qr); cl=np.sqrt(G_*hl); cr=np.sqrt(G_*hr); ap=max(ul+cl,ur+cr,0.); an=min(ul-cl,ur-cr,0.); d=ap-an; am[i]=max(am[i],ap,-an)
            if d<1e-7: FX[i,j,0]=0.; FX[i,j,1]=0.; FX[i,j,2]=0.; continue
            pl=hl*ul; pr=hr*ur; ql=hl*vl; qr=hr*vr
            FX[i,j,0]=(ap*pl-an*pr+ap*an*(hr-hl))/d; FX[i,j,1]=(ap*(pl*ul+.5*G_*hl*hl)-an*(pr*ur+.5*G_*hr*hr)+ap*an*(pr-pl))/d; FX[i,j,2]=(ap*pl*vl-an*pr*vr+ap*an*(qr-ql))/d
    for i in nb.prange(n):
        for j in range(1,m):
            j0,j1=j-1,j; a=max(j0-1,0); b=min(j1+1,m-1)
            sl=mm(TH*(w[i,j0]-w[i,a]),.5*(w[i,j1]-w[i,a]),TH*(w[i,j1]-w[i,j0])); sr=mm(TH*(w[i,j1]-w[i,j0]),.5*(w[i,b]-w[i,j0]),TH*(w[i,b]-w[i,j1]))
            wl=w[i,j0]+.5*sl; wr=w[i,j1]-.5*sr; Bf=By[i,j]; Bl=By[i,j0] if j0>0 else B[i,j0]; Br=By[i,j1+1] if j1+1<m else B[i,j1]
            if wl<Bf: wl=Bf
            elif 2*w[i,j0]-wl<Bl: wl=2*w[i,j0]-Bl
            if wr<Bf: wr=Bf
            elif 2*w[i,j1]-wr<Br: wr=2*w[i,j1]-Br
            hl=max(wl-Bf,0.); hr=max(wr-Bf,0.)
            pl=p[i,j0]+.5*mm(TH*(p[i,j0]-p[i,a]),.5*(p[i,j1]-p[i,a]),TH*(p[i,j1]-p[i,j0])); pr=p[i,j1]-.5*mm(TH*(p[i,j1]-p[i,j0]),.5*(p[i,b]-p[i,j0]),TH*(p[i,b]-p[i,j1]))
            ql=q[i,j0]+.5*mm(TH*(q[i,j0]-q[i,a]),.5*(q[i,j1]-q[i,a]),TH*(q[i,j1]-q[i,j0])); qr=q[i,j1]-.5*mm(TH*(q[i,j1]-q[i,j0]),.5*(q[i,b]-q[i,j0]),TH*(q[i,b]-q[i,j1]))
            ul=vel(hl,pl); ur=vel(hr,pr); vl=vel(hl,ql); vr=vel(hr,qr); cl=np.sqrt(G_*hl); cr=np.sqrt(G_*hr); ap=max(vl+cl,vr+cr,0.); an=min(vl-cl,vr-cr,0.); d=ap-an; am[i]=max(am[i],ap,-an)
            if d<1e-7: FY[i,j,0]=0.; FY[i,j,1]=0.; FY[i,j,2]=0.; continue
            pl=hl*ul; pr=hr*ur; ql=hl*vl; qr=hr*vr
            FY[i,j,0]=(ap*ql-an*qr+ap*an*(hr-hl))/d; FY[i,j,1]=(ap*ql*ul-an*qr*ur+ap*an*(pr-pl))/d; FY[i,j,2]=(ap*(ql*vl+.5*G_*hl*hl)-an*(qr*vr+.5*G_*hr*hr)+ap*an*(qr-ql))/d
    for j in range(m):                                                             # ends of the reach: whatever is there flows through
        for e,i in ((0,0),(n,n-1)):
            h=max(w[i,j]-B[i,j],0.); u=vel(h,p[i,j]); v=vel(h,q[i,j]); FX[e,j,0]=h*u; FX[e,j,1]=h*u*u+.5*G_*h*h; FX[e,j,2]=h*u*v
    for i in nb.prange(n):                                                         # solid banks
        for e,j in ((0,0),(m,m-1)): h=max(w[i,j]-B[i,j],0.); FY[i,e,0]=0.; FY[i,e,1]=0.; FY[i,e,2]=.5*G_*h*h
    for i in nb.prange(n):
        for j in range(m):
            h=max(w[i,j]-B[i,j],0.); bxl=Bx[i,j] if i>0 else B[i,j]; bxr=Bx[i+1,j] if i<n-1 else B[i,j]; byl=By[i,j] if j>0 else B[i,j]; byr=By[i,j+1] if j<m-1 else B[i,j]
            R0[i,j]=-(FX[i+1,j,0]-FX[i,j,0]+FY[i,j+1,0]-FY[i,j,0])/dx; R1[i,j]=-(FX[i+1,j,1]-FX[i,j,1]+FY[i,j+1,1]-FY[i,j,1])/dx-G_*h*(bxr-bxl)/dx; R2[i,j]=-(FX[i+1,j,2]-FX[i,j,2]+FY[i,j+1,2]-FY[i,j,2])/dx-G_*h*(byr-byl)/dx
    return am.max()
@nb.njit(parallel=True,fastmath=True)
def upd(w,p,q,B,R0,R1,R2,dt,man,w0,p0,q0,c):
    n,m=w.shape
    for i in nb.prange(n):
        for j in range(m):
            a=w[i,j]+dt*R0[i,j]; b=p[i,j]+dt*R1[i,j]; d=q[i,j]+dt*R2[i,j]
            a=c*w0[i,j]+(1-c)*a; b=c*p0[i,j]+(1-c)*b; d=c*q0[i,j]+(1-c)*d
            if a<B[i,j]: a=B[i,j]
            h=a-B[i,j]
            if h<2e-3: b=0.; d=0.
            else: s=np.sqrt(b*b+d*d)/h; f=1/(1+dt*G_*man*man*s/max(h,.03)**1.33333); b*=f; d*=f
            w[i,j]=a; p[i,j]=b; q[i,j]=d
@nb.njit(parallel=True,fastmath=True)
def foamstep(F,N,w,p,q,B,dx,dt,tau,gain):
    """white water: born where the flow slams together or plunges, carried along, dies away"""
    n,m=F.shape
    for i in nb.prange(1,n-1):
        for j in range(1,m-1):
            h=w[i,j]-B[i,j]
            if h<.012: N[i,j]=F[i,j]*.9; continue
            u=vel(h,p[i,j]); v=vel(h,q[i,j]); ue=vel(w[i+1,j]-B[i+1,j],p[i+1,j]); uw=vel(w[i-1,j]-B[i-1,j],p[i-1,j]); vn=vel(w[i,j+1]-B[i,j+1],q[i,j+1]); vs=vel(w[i,j-1]-B[i,j-1],q[i,j-1]); un=vel(w[i,j+1]-B[i,j+1],p[i,j+1]); us=vel(w[i,j-1]-B[i,j-1],p[i,j-1])
            dv=-(ue-uw+vn-vs)/(2*dx); sh=abs(un-us)/(2*dx); sp=np.sqrt(u*u+v*v); fr=sp/np.sqrt(G_*h+1e-6)
            src=gain*(max(dv-.55,0.)*1.0+max(sh-1.9,0.)*.22+max(fr-2.1,0.)*max(sp-2.2,0.)*.42)
            fx=u*(F[i,j]-F[i-1,j]) if u>0 else u*(F[i+1,j]-F[i,j]); fy=v*(F[i,j]-F[i,j-1]) if v>0 else v*(F[i,j+1]-F[i,j]); N[i,j]=min(max(F[i,j]+dt*(-(fx+fy)/dx+src*(1.15-F[i,j])-F[i,j]/tau),0.),1.15)
def flow(B,dx,T,hin,uin,man=.04,TH=1.3,cfl=.22,tau=2.2,gain=1.6,w=None,shots=0,log=None):
    """B[i along, j across] bed. Runs T seconds, returns surface, u, v, foam (and a few later moments)"""
    B=np.ascontiguousarray(B.astype(np.float64)); n,m=B.shape; Bx=np.zeros((n+1,m)); By=np.zeros((n,m+1)); Bx[1:n]=.5*(B[1:]+B[:-1]); Bx[0]=B[0]; Bx[n]=B[-1]; By[:,1:m]=.5*(B[:,1:]+B[:,:-1]); By[:,0]=B[:,0]; By[:,m]=B[:,-1]
    B=.25*(Bx[1:]+Bx[:-1]+By[:,1:]+By[:,:-1]); wet0=np.maximum(hin-(B[0]-B[0].min()),0); 
    if w is None: lo=np.sort(B,1)[:,:max(m//3,1)].mean(1)[:,None]; w=np.maximum(B,lo+hin*.9)
    p=(w-B)*uin; q=np.zeros_like(w); R=[np.zeros_like(w) for _ in range(3)]; F=np.zeros_like(w); N=F.copy(); t=0.; dt=.004; k=0; out=[]
    while t<T:
        w[:3]=B[:3]+wet0; p[:3]=wet0*uin; q[:3]=0; w0,p0,q0=w.copy(),p.copy(),q.copy(); a=rhs(w,p,q,B,Bx,By,dx,*R,TH); dt=min(cfl*dx/max(a,1.),.02); upd(w,p,q,B,*R,dt,man,w0,p0,q0,0.); rhs(w,p,q,B,Bx,By,dx,*R,TH); upd(w,p,q,B,*R,dt,man,w0,p0,q0,.5)
        if t>T*.35 and k%4==0: foamstep(F,N,w,p,q,B,dx,dt*4,tau,gain); F,N=N,F
        t+=dt; k+=1
        if log and k%log==0: print('   t',round(t,2),'dt',round(dt,4),'max speed',round(float(a),1),'mean h',round(float((w-B).mean()),3),flush=True)
        if shots and t>T-shots*.25 and len(out)<shots and t>T-(shots-len(out))*.25: h=np.maximum(w-B,0); out.append((w.copy(),vel_(h,p),vel_(h,q),F.copy()))
    h=np.maximum(w-B,0); print('flow',k,'steps, water depth',np.percentile(h[h>.02],[5,50,95]).round(2),'speed',np.percentile(np.hypot(vel_(h,p),vel_(h,q))[h>.02],[5,50,95]).round(2),flush=True); return w,vel_(h,p),vel_(h,q),F,out
def vel_(h,q): h4=h**4; return np.sqrt(2)*h*q/np.sqrt(h4+np.maximum(h4,1e-6))
@nb.njit(parallel=True,fastmath=True)
def lic(N,u,v,L):
    """streaks: noise smeared along the current"""
    n,m=N.shape; O=np.zeros_like(N)
    for i in nb.prange(n):
        for j in range(m):
            s=N[i,j]; c=1.
            for sg in(-1,1):
                x,y=float(i),float(j)
                for k in range(L):
                    a,b=int(x+.5),int(y+.5); U,V=u[a,b],v[a,b]; r=np.sqrt(U*U+V*V)
                    if r<.03: break
                    x+=sg*U/r; y+=sg*V/r
                    if x<0 or y<0 or x>n-1.51 or y>m-1.51: break
                    f=1-(k+1)/(L+1.); s+=N[int(x+.5),int(y+.5)]*f; c+=f
            O[i,j]=s/c
    return O
if __name__=='__main__':
    import time; t0=time.time(); g=np.random.default_rng(1); dx=.15; n,m=300,88; s=np.arange(n)*dx; W=(np.arange(m)-m/2)*dx; B=(-.12*s)[:,None]+.05*W[None]**2*.6; S,WW=np.meshgrid(s,W,indexing='ij')
    for _ in range(26): a,b,r=g.uniform(2,43),g.uniform(-4,4),g.uniform(.4,1.2); d2=((S-a)**2+(WW-b)**2)/r**2; B=np.maximum(B,(-.12*a)+.05*b*b*.6-.2*r+r*.9*np.sqrt(np.maximum(1-d2,0))-9*(d2>1))
    w,u,v,F,_=flow(B,dx,2.,.5,2.,log=200); print(round(time.time()-t0,1),'s'); w,u,v,F,_=flow(B,dx,12.,.5,2.); print(round(time.time()-t0,1),'s')
    import cv2; h=w-B; O=lic(g.random((n,m)),u,v,14); im=np.stack([np.clip(F,0,1),np.clip((w+.12*s[:,None])*1.2+.3,0,1),np.clip(np.hypot(u,v)/6,0,1),(O-.3)/.4],0); im=np.where(h[None]>.02,im,0); cv2.imwrite(__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/out/swe.png',(cv2.resize(np.concatenate(list(im),1).T,(1500,1760))*255).clip(0,255).astype(np.uint8))
