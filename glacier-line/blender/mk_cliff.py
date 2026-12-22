"""limestone face with the tunnel (right side) and the rock cut beside the line (left side), as fine surfaces that replace the coarse terrain there"""
from terrain import *; from rock import *; import time
from scipy.ndimage import gaussian_filter,gaussian_filter1d
t0=time.time()
def finish(name,B,amp,edge,seed,big,st,clear=None,cap=None,lift=0.):
    """B base surface (nt,ns,3); amp relief factor; edge 0 at the rim (dives under the ground) .. 1 inside"""
    nt,ns=B.shape[:2]; du=np.gradient(gaussian_filter(B,(3/st,3/st,0)),axis=0); dv=np.gradient(gaussian_filter(B,(3/st,3/st,0)),axis=1); n=np.cross(du,dv); n/=np.linalg.norm(n,axis=2,keepdims=True)+1e-9; global FLIP; FLIP=n[...,2].mean()<0; n=-n if FLIP else n
    h,cr,tone=limestone(B.reshape(-1,3),seed,big); h=h.reshape(nt,ns); o=(h*amp+lift)*edge-1.6*(1-edge)
    if cap is not None: o=np.minimum(o,cap)
    V=B+n*o[...,None]
    if clear is not None: V=clear(V,n)
    smooth=gaussian_filter(o,1.1/st); cav=np.clip((smooth-o)/.55,-1,1); return V.astype(np.float32),n.astype(np.float32),cr.reshape(nt,ns)*np.clip(amp,0,1),tone.reshape(nt,ns),cav.astype(np.float32)
def faces(nt,ns,keep=None):
    i=np.arange((nt-1)*(ns-1)); r,c=divmod(i,ns-1); a=r*ns+c; f=np.stack([a,a+1,a+ns+1,a+ns],1)
    if keep is not None: k=keep.ravel(); f=f[k[f].all(1)]
    return f if FLIP else f[:,::-1]
def compact(V,f,*att):
    u=np.unique(f); m=np.full(V.reshape(-1,3).shape[0],-1); m[u]=np.arange(len(u)); return V.reshape(-1,3)[u],m[f].astype(np.int32),[a.ravel()[u].astype(np.float32) for a in att]
out={}
# ---------------------------------------------------------------- right side
q=resample(np.c_[FACE,np.zeros(len(FACE))],.5)[:,:2]; i0=np.argmin(np.hypot(q[:,0]-61.8,q[:,1]-152)); tg=np.gradient(gaussian_filter1d(q,8,axis=0),axis=0); tg/=np.linalg.norm(tg,axis=1,keepdims=True); T=(np.arange(len(q))-i0)*.5; N=np.stack([tg[:,1],-tg[:,0]],-1)
if (N[i0]*np.array([-1,-.3])).sum()<0: N=-N
st=.15; t=np.arange(-27,152,st); U=np.arange(-47,62,.5); qt=np.stack([np.interp(t,T,q[:,k]) for k in(0,1)],-1); nt_=np.stack([np.interp(t,T,N[:,k]) for k in(0,1)],-1); nt_/=np.linalg.norm(nt_,axis=1,keepdims=True)
PX=qt[:,None]-nt_[:,None]*U[None,:,None]; H=height(PX[...,0],PX[...,1]); H=gaussian_filter(H,(1.2/st,1.6)); H=np.maximum.accumulate(H,axis=1)+np.arange(len(U))*1e-3
S=np.concatenate([np.zeros((len(t),1)),np.cumsum(np.hypot(np.diff(U)[None],np.diff(H,axis=1)),1)],1); LN=S[:,-1]; ns=int(np.median(LN)/st); w=np.linspace(0,1,ns); B=np.empty((len(t),ns,3)); UU=np.empty((len(t),ns))
for i in range(len(t)): s=w*LN[i]; u=np.interp(s,S[i],U); UU[i]=u; B[i,:,:2]=qt[i]-nt_[i]*u[:,None]; B[i,:,2]=np.interp(s,S[i],H[i])
zz=B[...,2]-RZ; TT=np.broadcast_to(t[:,None],zz.shape); e=np.minimum.reduce([ss(0,5,TT+27),ss(0,8,152-TT),ss(0,5,w[None]*LN[:,None]),ss(0,7,(1-w[None])*LN[:,None])])
pd=np.maximum(np.abs(TT)-5.2,0)**2+np.maximum(np.maximum(zz-8.2,-1.2-zz),0)**2; pd=np.sqrt(pd)                                                                                 # distance from the portal wall
r,d=rail_dist(B[...,0],B[...,1],step=.5); under=(1-ss(5,9,r))*(d>-1)*(d<34)*(zz<-.5)*(zz>-16)                                                                                      # room for the last arch
amp=ss(.4,9,pd)*(1-under*.8)*(.35+.65*ss(6,20,np.abs(TT)+np.maximum(zz-8,0)*1.4)); lift=.8*ss(1,6,pd)*(1-under)
def clear(V,n):
    """keep the train, the masonry front and the arch free"""
    for _ in range(14):
        r,d=rail_dist(V[...,0],V[...,1],d0=-40,d1=60,step=.5); z=V[...,2]-RZ; bad=((r<3.7)&(z>-1.2)&(z<7.2)&(d>.2)&(d<40))|((r<5.25)&(z>-1.2)&(z<8.3)&(d>.02)&(d<14))|((r<3.4)&(z<=-1.2)&(z>-17)&(d>3.2)&(d<18))
        if not bad.any(): break
        V=np.where(bad[...,None],V-n*.35,V)
    return V
V,n,cr,tone,cav=finish('face',B,amp,e,41,1.,st,clear,lift=lift); r,d=rail_dist(V[...,0],V[...,1],d0=-60,d1=40,step=.5); z=V[...,2]-RZ; hole=(np.abs(r)<4.6)&(z>-1.0)&(z<7.4)&(d<1.2)&(d>-12); f=faces(len(t),ns,~hole)
v,f,at=compact(V,f,cr,tone,cav); out.update(face_v=v,face_f=f,face_cr=at[0],face_tone=at[1],face_cav=at[2]); print('face',V.shape,len(f),'normal up',n[...,2].mean().round(2),'out',(n[600,500]*np.r_[nt_[600],0]).sum().round(2),round(time.time()-t0,1)); np.savez(G+'face_grid.npz',V=V[::4,::4],n=n[::4,::4],t=t[::4],u=UU[::4,::4])
foot=(TT>-24)&(TT<147)&(w[None]*LN[:,None]>5.5)&((1-w[None])*LN[:,None]>7.5); FP=B[foot][:,:2]
# ---------------------------------------------------------------- left side: rock cut on the uphill side of the line
st=.075; dd=np.arange(96,206,st); p,_,nn=rail(dd); lat=np.arange(2.7,24,.25); X=p[:,None]+nn[:,None]*lat[None,:,None]
from nearmesh import near_h
xs=np.arange(X[...,0].min()-2,X[...,0].max()+2,.3); ys=np.arange(X[...,1].min()-2,X[...,1].max()+2,.3); GX,GY=np.meshgrid(xs,ys); GH=near_h(GX,GY)[0]; GH=gaussian_filter(GH,3.)
H=map_coordinates(GH,[(X[...,1]-ys[0])/.3,(X[...,0]-xs[0])/.3],order=1); H=np.maximum.accumulate(H,axis=1); S=np.concatenate([np.zeros((len(dd),1)),np.cumsum(np.hypot(.25,np.diff(H,axis=1)),1)],1); LN=S[:,-1]; ns=int(np.median(LN)/st); w=np.linspace(0,1,ns); B=np.empty((len(dd),ns,3))
for i in range(len(dd)): s=w*LN[i]; u=np.interp(s,S[i],lat); B[i,:,:2]=p[i]+nn[i]*u[:,None]; B[i,:,2]=np.interp(s,S[i],H[i])
D=np.broadcast_to(dd[:,None],B.shape[:2]); e=np.minimum.reduce([ss(0,6,D-96),ss(0,6,206-D),ss(0,1.2,w[None]*LN[:,None]),ss(0,6,(1-w[None])*LN[:,None])]); gy=np.gradient(gaussian_filter(B[...,2],(20,20)),axis=1)/st; steep=ss(.30,.72,gy); lum=ss(-.25,.45,fbm(B[...,0],B[...,1],B[...,2],scale=9,oct=3,seed=301)+.15)
e=e*np.clip(steep*1.2*(.25+.75*lum),0,1); sl=np.array([rail_dist(B[...,0],B[...,1],step=.5)[0]])[0]; amp=.55*ss(2.6,7.,sl)+.06
def clear2(V,n):
    for _ in range(10):
        r,_=rail_dist(V[...,0],V[...,1],d0=60,d1=240,step=.5); z=V[...,2]-RZ; bad=(r<2.75)&(z>-.75)
        if not bad.any(): break
        V=np.where(bad[...,None],V+np.array([0,0,0])-n*.2,V)
    return V
nn2=np.cross(np.gradient(B,axis=0),np.gradient(B,axis=1)); 
V,n,cr,tone,cav=finish('cut',B if nn2[...,2].mean()>0 else B,amp,e,77,.42,st,None,lift=.25); f=faces(len(dd),ns); v,f,at=compact(V,f,cr,tone,cav); out.update(cut_v=v,cut_f=f,cut_cr=at[0],cut_tone=at[1],cut_cav=at[2]); print('cut',V.shape,len(f),'normal up',n[...,2].mean().round(2),round(time.time()-t0,1))
np.savez(G+'rock.npz',foot=FP[::7].astype(np.float32),**out); print('saved',round(time.time()-t0,1))
