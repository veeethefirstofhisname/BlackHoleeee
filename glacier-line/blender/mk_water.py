"""mountain stream with steps and pools, and the fall that slides down the rock face"""
from terrain import *; from scipy.spatial import cKDTree; import time
from scipy.ndimage import gaussian_filter1d,gaussian_filter
g=np.random.default_rng(9); LIP=(13.,-10.); t0=time.time(); out={}
q=np.load(G+'near.npz'); NV=q['v']; X0,Y0=NV[0,0,0],NV[0,0,1]; gz=lambda x,y:map_coordinates(NV[...,2],[(y-Y0)/.6,(x-X0)/.6],order=1,mode='nearest')
# ------------------------------------------------ stream and brook
VV=[];FF=[];FO=[];DE=[];FL=[];ST=[]; nv=0; LV={}
def water(tag,ax,half,fl,step,bould,bank,rmax,st=.12):
    """steps and pools along the axis, boulders with a wake, white water where it falls"""
    global nv
    s=np.arange(len(ax))*st; c=ax[:,:2].copy(); tg=np.gradient(gaussian_filter1d(c,20,axis=0),axis=0); tg/=np.linalg.norm(tg,axis=1,keepdims=True); nn=np.stack([-tg[:,1],tg[:,0]],-1); br=[0.]
    while br[-1]<s[-1]+20: br.append(br[-1]+g.uniform(*step))
    br=np.array(br); zs=np.interp(br,s,fl); z=np.zeros(len(s)); drop=np.zeros(len(s))
    for a,b_ in zip(range(len(br)-1),range(1,len(br))): k=(s>=br[a])&(s<br[b_]); u=(s[k]-br[a])/(br[b_]-br[a]); w=g.uniform(.13,.26); dz=zs[b_]-zs[a]; z[k]=zs[a]+dz*(.22*u+.78*ss(1-w,1.,u)); drop[k]=ss(1-w*1.1,1-w*.4,u)*min(abs(dz)/1.2,1.3)
    z=gaussian_filter1d(z,3); dn=drop.copy()
    for i in range(1,len(dn)): dn[i]=max(dn[i],dn[i-1]*.984)
    W=np.arange(-half,half+.01,st); S,Wm=np.meshgrid(s,W,indexing='ij'); lag=fbm(S*0+Wm*.35,S*.12,scale=1.,oct=2,seed=3)*2.2; ii=np.clip((S+lag)/st,0,len(s)-1); Z=map_coordinates(z,[ii.ravel()],order=1).reshape(S.shape); D=map_coordinates(dn,[ii.ravel()],order=1).reshape(S.shape); P=c[:,None]+nn[:,None]*Wm[...,None]; X,Y=P[...,0],P[...,1]
    nb=int(s[-1]*bould); bs=g.uniform(0,s[-1],nb); bw=g.uniform(-half*.82,half*.82,nb); r_=np.exp(g.normal(-.45,.42,nb)).clip(.25,rmax); bi=np.clip((bs/st).astype(int),0,len(s)-1); bp=c[bi]+nn[bi]*bw[:,None]; ok=np.ones(nb,bool); o=np.argsort(-r_)
    for a in range(nb):
        for b_ in range(a):
            if ok[o[a]] and ok[o[b_]] and np.hypot(*(bp[o[a]]-bp[o[b_]]))<(r_[o[a]]+r_[o[b_]])*.85: ok[o[a]]=False; break
    bs,bw,r_,bp=bs[ok],bw[ok],r_[ok],bp[ok]; hump=np.zeros(S.shape); wake=np.zeros(S.shape)
    for a in range(len(bs)):
        r=r_[a]; i0,i1=max(int((bs[a]-3*r)/st),0),min(int((bs[a]+9*r)/st),len(s)); ds=S[i0:i1]-bs[a]; dw=Wm[i0:i1]-bw[a]; hump[i0:i1]+=.16*r*np.exp(-((ds+r*.9)/(.6*r))**2-(dw/(.9*r))**2)-.13*r*np.exp(-((ds-r*1.0)/(.7*r))**2-(dw/(.7*r))**2); wake[i0:i1]=np.maximum(wake[i0:i1],np.exp(-(np.abs(dw)/(r*(.75+.12*np.maximum(ds,0)/r)))**2)*ss(-r*1.3,-r*.5,ds)*np.exp(-np.maximum(ds,0)/(3.4*r)))
    st1=fbm(S*.55,Wm*2.1,scale=1.,oct=5,seed=11); st2=ridged(S*.8,Wm*2.6,scale=1.,oct=5,seed=12); st3=fbm(S*2.2,Wm*5.5,scale=1.,oct=4,seed=13)
    Z=Z+hump+(st1*.16+(st2-.45)*.13)*(.22+1.25*D)+st3*.035*(.3+D)-.05*(Wm/half)**4; dep=Z-gz(X,Y); ln=ridged(S*.34+st1*.25,Wm*2.3+fbm(S*.5,Wm*.8,scale=1.,oct=3,seed=14)*.9,scale=1.,oct=4,seed=15); base=np.clip(D*1.15,0,1); foam=np.clip(np.maximum(base*(.62+.62*st2+.35*st1),wake*(.72+.5*st2))-.07,0,1); trail=np.clip(D*.9+wake*.7+.16,0,1)*ss(.62,.86,ln)*.62; foam=np.maximum(foam,trail)*ss(.0,.10,dep+.05); foam=np.maximum(foam,.42*ss(.12,.02,dep)*ss(.35,.6,st2))
    k=dep>-.06; i=np.arange((len(s)-1)*(len(W)-1)); a_,c_=divmod(i,len(W)-1); a=a_*len(W)+c_; f=np.stack([a,a+len(W),a+len(W)+1,a+1],1); f=f[k.ravel()[f].any(1)]; u=np.unique(f); m=np.full(S.size,-1); m[u]=np.arange(len(u)); v=np.stack([X,Y,Z],-1).reshape(-1,3)[u]; f=m[f]
    if np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,3]]-v[f[:,0]])[:,2].mean()<0: f=f[:,::-1]
    VV.append(v);FF.append(f+nv);FO.append(foam.ravel()[u]);DE.append(dep.ravel()[u]);FL.append(np.stack([S.ravel()[u],Wm.ravel()[u]],-1)); nv+=len(v); print(tag,len(v),'boulders',len(bs),round(time.time()-t0,1))
    bz=map_coordinates(z,[bs/st],order=1); ST.append(np.stack([bp[:,0],bp[:,1],bz-r_*.42,g.integers(0,5,len(bs)),r_/1.05,g.uniform(0,6.283,len(bs)),g.normal(0,.18,len(bs)),g.normal(0,.18,len(bs))],-1))
    if tag=='stream':                                                                   # big ones that line both banks
        nb=int(s[-1]*.62); bs=g.uniform(0,s[-1],nb); bw=g.choice([-1,1],nb)*(half*.80+np.abs(g.normal(0,half*.26,nb))); r_=np.exp(g.normal(-.10,.42,nb)).clip(.45,2.3); bi=np.clip((bs/st).astype(int),0,len(s)-1); p=c[bi]+nn[bi]*bw[:,None]; pd=cKDTree(resample(PATH,1.)[:,:2]).query(p)[0]; k=pd>1.4+r_; k&=np.array([min(np.hypot(*(q_-rail([d_])[0][0])) for d_ in np.arange(0,L_ARC,22.7))>3.4+rr_ for q_,rr_ in zip(p,r_)]); p,r_=p[k],r_[k]; ST.append(np.stack([p[:,0],p[:,1],np.minimum(gz(p[:,0],p[:,1]),z[bi[k]]+.8)-r_*.40,g.integers(0,5,len(p)),r_/1.05,g.uniform(0,6.283,len(p)),g.normal(0,.22,len(p)),g.normal(0,.22,len(p))],-1))
    nb=int(s[-1]*bank); bs=g.uniform(0,s[-1],nb); bw=g.choice([-1,1],nb)*(half*.60+np.abs(g.normal(0,half*.30,nb))); r_=np.exp(g.normal(-1.45,.55,nb)).clip(.10,rmax*.7); bi=np.clip((bs/st).astype(int),0,len(s)-1); p=c[bi]+nn[bi]*bw[:,None]; pd=cKDTree(resample(PATH,1.)[:,:2]).query(p)[0]; k=pd>1.5+r_; p,r_=p[k],r_[k]; ST.append(np.stack([p[:,0],p[:,1],gz(p[:,0],p[:,1])-r_*.30,g.integers(0,18,len(p)),r_/1.05,g.uniform(0,6.283,len(p)),g.normal(0,.25,len(p)),g.normal(0,.25,len(p))],-1)); LV[tag]=(c,z)
from swe import flow
def big(tag,r_med,sg,lo,hi,dens,s,half,off,spread,c,nn,st):
    nb=int(s[-1]*dens); bs=g.uniform(0,s[-1],nb); bw=(g.choice([-1,1],nb)*(half*off+np.abs(g.normal(0,half*spread,nb)))) if off>0 else g.uniform(-half*spread,half*spread,nb); return bs,bw,np.exp(g.normal(np.log(r_med),sg,nb)).clip(lo,hi)
def torrent(tag,ax,half,fl,step,dx,hin,uin,T,dens,up=2,shots=0):
    """a real flow over steps, pools and boulders; the picture mesh is refined afterwards"""
    global nv
    st=dx; s=np.arange(len(ax))*st; c=ax[:,:2].copy(); tg=np.gradient(gaussian_filter1d(c,2.4/st,axis=0),axis=0); tg/=np.linalg.norm(tg,axis=1,keepdims=True); nn=np.stack([-tg[:,1],tg[:,0]],-1); br=[0.]
    while br[-1]<s[-1]+20: br.append(br[-1]+g.uniform(*step))
    br=np.array(br); zs=np.interp(br,s,fl); z=np.zeros(len(s)); pool=np.zeros(len(s))
    for a,b_ in zip(range(len(br)-1),range(1,len(br))): k=(s>=br[a])&(s<br[b_]); u=(s[k]-br[a])/(br[b_]-br[a]); w=g.uniform(.30,.62); dz=zs[b_]-zs[a]; z[k]=zs[a]+dz*(.24*u+.76*ss(1-w,1.,u)); pool[k]=ss(0,.18,u)*ss(1-w*.6,.18,u)*g.uniform(.5,1.)
    z=gaussian_filter1d(z,.5/st); W=np.arange(-half,half+.01,st); S,Wm=np.meshgrid(s,W,indexing='ij'); P=c[:,None]+nn[:,None]*Wm[...,None]; X,Y=P[...,0],P[...,1]; gr=gz(X,Y)
    wl=half*(.70+.34*fbm(s*1.,0*s,scale=9.,oct=3,seed=41)); wr=half*(.70+.34*fbm(s*1.,0*s+50,scale=9.,oct=3,seed=42)); sidew=np.where(Wm<0,-Wm/wl[:,None],Wm/wr[:,None]); mid_=fbm(S*.5,Wm*.8,scale=4.,oct=4,seed=43)
    B=z[:,None]-hin*1.05-pool[:,None]*hin*1.1*(1-np.minimum(sidew,1)**2)+hin*1.35*np.maximum(sidew-.25,0)**2.2*1.5+mid_*hin*.95+fbm(S,Wm,scale=.9,oct=3,seed=44)*hin*.22; B=np.maximum(B,gr-.02)
    # boulders: a few big ones in the bed, crowds on the drops, a rim along both banks
    b1=big(tag,.55*hin/.5,.45,.22*hin/.5,1.7*hin/.5,dens,s,half,0,.80,c,nn,st); b2=big(tag,.80*hin/.5,.42,.35*hin/.5,2.2*hin/.5,dens*1.25,s,half,.74,.22,c,nn,st); bs=np.r_[b1[0],b2[0]]; bw=np.r_[b1[1],b2[1]]; r_=np.r_[b1[2],b2[2]]; bi=np.clip((bs/st).astype(int),0,len(s)-1); bp=c[bi]+nn[bi]*bw[:,None]; ok=np.ones(len(bs),bool); o=np.argsort(-r_); PT=cKDTree(resample(PATH,1.)[:,:2]); PR_=[rail([d_])[0][0] for d_ in np.arange(0,L_ARC,22.7)]
    ok&=PT.query(bp)[0]>1.3+r_; ok&=np.min([np.hypot(bp[:,0]-q_[0],bp[:,1]-q_[1]) for q_ in PR_],0)>3.3+r_; kept=[]
    for a in o:
        if ok[a] and all(np.hypot(*(bp[a]-bp[b_]))>(r_[a]+r_[b_])*.80 for b_ in kept[-400:] if abs(bs[a]-bs[b_])<5): kept.append(a)
    kept=np.array(kept); bs,bw,r_,bp,bi=bs[kept],bw[kept],r_[kept],bp[kept],bi[kept]; base=np.maximum(map_coordinates(B,[bs/st,(bw+half)/st],order=1,mode='nearest'),z[bi]-hin*1.2); bz=base+r_*g.uniform(.10,.42,len(r_))              # centre height
    for a in range(len(bs)):
        r=r_[a]; i0,i1=max(int((bs[a]-r)/st)-1,0),min(int((bs[a]+r)/st)+2,len(s)); d2=((S[i0:i1]-bs[a])**2+(Wm[i0:i1]-bw[a])**2)/(r*.93)**2; B[i0:i1]=np.where(d2<1,np.maximum(B[i0:i1],bz[a]+r*.86*np.sqrt(np.maximum(1-d2,0))),B[i0:i1])
    w,u,v,F,sh=flow(B,dx,T,hin,uin,man=.045,shots=shots,tau=2.0,gain=1.9); h=np.maximum(w-B,0); print(tag,'flow done',round(time.time()-t0,1),'foam',np.percentile(F[h>.05],[10,50,90]).round(2),flush=True)
    psi=np.cumsum(np.maximum(h*u,0),1)*st; psi=psi/max(psi[:,-1].mean(),1e-6)*2*half*.8; big_=lambda A,o=1:cv2.resize(A.astype(np.float32),None,fx=up,fy=up,interpolation=cv2.INTER_CUBIC if o else cv2.INTER_LINEAR)
    # surface where it is dry: carry the neighbouring water level into the stones, so the edge is clean
    wet=(h>.02).astype(np.float64); fl_=gaussian_filter(np.where(wet>0,w,0),1.6)/np.maximum(gaussian_filter(wet,1.6),1e-3); w2=np.where(wet>0,w,np.where(gaussian_filter(wet,1.6)>.03,np.minimum(fl_,B-.01),B-.35))
    Zb,Fb,Hb,Pb=big_(w2),big_(F,0),big_(np.where(wet>0,h,-.05),0),big_(psi,0); Sb,Wb,Xb,Yb=big_(S,0),big_(Wm,0),big_(X,0),big_(Y,0); sp=big_(np.hypot(u,v),0); tb=fbm(Sb*.9,Pb*3.2,scale=1.,oct=5,seed=11); tr=ridged(Sb*1.3,Pb*2.2,scale=1.,oct=5,seed=12)-.45; tf=fbm(Sb*3.4,Pb*8.,scale=1.,oct=3,seed=13); am=(.15+.85*np.clip(Fb,0,1))*ss(0,.14,Hb)*(hin/.5); Zb=Zb+(tb*.13+tr*.10+tf*.045)*am; dep=np.where(Hb>0,Zb-big_(gr),Hb)
    k=Hb>-.03; n_,m_=Zb.shape; i=np.arange((n_-1)*(m_-1)); a_,c_=divmod(i,m_-1); a=a_*m_+c_; f=np.stack([a,a+m_,a+m_+1,a+1],1); f=f[k.ravel()[f].any(1)]; uq=np.unique(f); mm=np.full(n_*m_,-1); mm[uq]=np.arange(len(uq)); vv=np.stack([Xb,Yb,Zb],-1).reshape(-1,3)[uq]; f=mm[f]
    if np.cross(vv[f[:,1]]-vv[f[:,0]],vv[f[:,3]]-vv[f[:,0]])[:,2].mean()<0: f=f[:,::-1]
    VV.append(vv);FF.append(f+nv);FO.append(np.clip(Fb,0,1.2).ravel()[uq]);DE.append(np.minimum(dep,Hb+.25).ravel()[uq]);FL.append(np.stack([Sb.ravel()[uq],Pb.ravel()[uq]],-1)); nv+=len(vv); print(tag,len(vv),'boulders',len(bs),round(time.time()-t0,1),flush=True)
    VEL.append(np.c_[(tg[:,None]*u[...,None]+nn[:,None]*v[...,None]).reshape(-1,2),np.stack([X,Y,w,h],-1).reshape(-1,4)][h.ravel()>.05].astype(np.float32))
    ST.append(np.stack([bp[:,0],bp[:,1],bz-.02,g.integers(0,5,len(bs)),r_/1.05,g.uniform(0,6.283,len(bs)),g.normal(0,.22,len(bs)),g.normal(0,.22,len(bs))],-1)); nb=int(s[-1]*2.2); bs=g.uniform(0,s[-1],nb); bw=g.choice([-1,1],nb)*(half*.62+np.abs(g.normal(0,half*.34,nb))); r_=np.exp(g.normal(-1.55,.55,nb)).clip(.09,.7)*(hin/.5)**.5; bi=np.clip((bs/st).astype(int),0,len(s)-1); p=c[bi]+nn[bi]*bw[:,None]; k=PT.query(p)[0]>1.4+r_; p,r_=p[k],r_[k]; ST.append(np.stack([p[:,0],p[:,1],np.maximum(gz(p[:,0],p[:,1]),0)-r_*.28,g.integers(0,18,len(p)),r_/1.05,g.uniform(0,6.283,len(p)),g.normal(0,.25,len(p)),g.normal(0,.25,len(p))],-1)); LV[tag]=(c,z); return dict(F=F,w=w,h=h,B=B,u=u,v=v,z=z)
VEL=[]; import cv2,sys
if 'sim' not in sys.argv:                                                            # the simulation takes minutes: reuse the last one
    q_=np.load(G+'stream.npz'); VV,FF,FO,DE,FL,VEL,ST=[[q_[k_]] for k_ in('v','f','foam','dep','flow','vel','stones')]
else:
    dx=.15; ax=resample(AXIS,dx); bb=bed(); ax[:,2]=np.interp(np.arange(len(ax))*dx,np.arange(len(bb))*.5,bb[:,2]); ax=ax[(ax[:,1]>16)&(ax[:,1]<416)]; D1=torrent('stream',ax,6.6,ax[:,2]-.72,(9,19),dx,.55,2.4,11.,.55)
    bk=resample(BROOK,.10); bz_=gaussian_filter1d(gz(bk[:,0],bk[:,1]),24); bz_=np.minimum.accumulate(bz_)+.42; w_=ss(len(bk)*.80,len(bk),np.arange(len(bk))); c_,z_=LV['stream']; bz_=bz_*(1-w_)+z_[cKDTree(c_).query(bk[-1,:2])[1]]*w_; D2=torrent('brook',bk,2.4,bz_,(1.8,4.6),.10,.26,1.4,8.,1.1)
    def pic(D,i0,i1,scale=3): s_=slice(i0,i1); a=[np.clip(D['F'][s_],0,1),np.clip((D['w']-D['z'][:,None])[s_]*.8+.6,0,1),np.clip(np.hypot(D['u'],D['v'])[s_]/6,0,1)]; return cv2.resize((np.concatenate([np.where(D['h'][s_]>.02,q_,0) for q_ in a],1).T*255).astype(np.uint8),None,fx=scale,fy=scale)
    ys_=ax[:,1]; i_=int(np.argmin(abs(ys_-90))); cv2.imwrite(__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/out/swe2.png',pic(D1,i_,i_+520)); cv2.imwrite(__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/out/swe3.png',pic(D2,0,460,3))
    np.savez(G+'stream.npz',v=np.concatenate(VV),f=np.concatenate(FF),foam=np.concatenate(FO),dep=np.concatenate(DE),flow=np.concatenate(FL),vel=np.concatenate(VEL),stones=np.concatenate(ST))
out['vel']=np.concatenate(VEL)
out.update(v=np.concatenate(VV).astype(np.float32),f=np.concatenate(FF).astype(np.int32),foam=np.concatenate(FO).astype(np.float32),dep=np.concatenate(DE).astype(np.float32),flow=np.concatenate(FL).astype(np.float32),stones=np.concatenate(ST).astype(np.float32))
# ------------------------------------------------ fall: drops followed down the rock
R=np.load(G+'rock.npz'); V=R['face_v']; F=R['face_f']; q_=resample(np.c_[FACE,np.zeros(len(FACE))],.5)[:,:2]; i0=np.argmin(np.hypot(q_[:,0]-61.8,q_[:,1]-152)); tp=14.; a_=q_[i0+int(tp/.5)]; box=(np.hypot(V[:,0]-a_[0]+8,V[:,1]-a_[1]+12)<34)&(V[:,2]<RZ+4); idx=np.nonzero(box)[0]; mp=np.full(len(V),-1); mp[idx]=np.arange(len(idx)); Fk=mp[F]; Fk=Fk[(Fk>=0).all(1)]; Vb=V[idx].astype(float); fn=np.cross(Vb[Fk[:,1]]-Vb[Fk[:,0]],Vb[Fk[:,3]]-Vb[Fk[:,0]]); Nb=np.zeros_like(Vb); [np.add.at(Nb,Fk[:,j],fn) for j in range(4)]; Nb/=np.linalg.norm(Nb,axis=1,keepdims=True)+1e-9
T=cKDTree(Vb); u,tt=face_uv(Vb[:,0],Vb[:,1]); zz=Vb[:,2]-RZ; best=None
def run(p0,v0,steps,dt=.03,keep=False):
    p,v=p0.copy(),v0.copy(); H=[p.copy()]
    for i in range(steps):
        v[:,2]-=9.81*dt; v*=(1-.035*np.minimum(np.linalg.norm(v,axis=1,keepdims=True)/6,2.)); p=p+v*dt; d,j=T.query(p,k=3,workers=-1); w=1/(d+.03); w/=w.sum(1,keepdims=True); q0=(Vb[j]*w[...,None]).sum(1); n0=(Nb[j]*w[...,None]).sum(1); n0/=np.linalg.norm(n0,axis=1,keepdims=True); h=((p-q0)*n0).sum(1); hit=h<.05; vn=(v*n0).sum(1); p[hit]+=n0[hit]*(.05-h[hit])[:,None]; v[hit]-=n0[hit]*(np.minimum(vn[hit],0)*(1.12+.25*g.random(hit.sum())))[:,None]; v[hit]=v[hit]*.965+g.normal(0,.10,(hit.sum(),3)); 
        if keep: H.append(p.copy())
    return (p,np.array(H)) if keep else p
k=np.nonzero((np.abs(tt-LIP[0])<2.2)&(np.abs(zz-LIP[1])<3.))[0]; e_=.8; pc=Vb[k].mean(0); uv=lambda x,y:float(face_uv(np.array([x]),np.array([y]))[0][0]); O=-np.array([uv(pc[0]+e_,pc[1])-uv(pc[0]-e_,pc[1]),uv(pc[0],pc[1]+e_)-uv(pc[0],pc[1]-e_),0]); O/=np.linalg.norm(O); print('outward',O.round(2),'normals out',np.percentile(Nb@O,[5,50,95]).round(2))
sc_=(Nb[k]@O)*.8+Nb[k,2]*.6+(Vb[k]@O-(Vb[k]@O).mean())*.25-.08*np.abs(zz[k]-LIP[1]); j=k[np.argmax(sc_)]; sd=np.cross(O,[0,0,1.]); print('lip',Vb[j].round(1),Nb[j].round(2)); n=3800
th=g.choice(5,n,p=[.30,.26,.20,.14,.10]); off=np.array([-.16,.0,.08,.16,-.24])[th]+g.normal(0,.085,n); p0=Vb[j][None]+O*(.45-1.5*g.random(n)**1.6)[:,None]+np.array([0,0,.10])+sd*off[:,None]+np.array([0,0,1.])*np.abs(g.normal(0,.07,n))[:,None]; e,H=run(p0,O*(1.25+.45*np.sin(th*2.1))[:,None]+sd*np.array([-.75,-.05,.50,1.15,-1.5])[th][:,None]+g.normal(0,.13,(n,3)),250,dt=.036,keep=True); H=H.transpose(1,0,2); print('mean path',[H[:,i].mean(0).round(1).tolist() for i in range(0,250,30)])
gl=gz(H[...,0],H[...,1]); fu=face_uv(H[...,0],H[...,1])[0]; end=(H[...,2]<gl+.03)&(fu<-25.5); L=np.where(end.any(1),end.argmax(1),H.shape[1]-1); slow=(np.linalg.norm(np.diff(H,axis=1),axis=2)<.014).cumsum(1)>12; L=np.minimum(L,np.where(slow.any(1),slow.argmax(1),H.shape[1])); K=80; C=np.empty((n,K,3),np.float32)
for i in range(n): m_=max(L[i],6); x_=np.linspace(0,m_-1,K); C[i]=np.stack([np.interp(x_,np.arange(m_),gaussian_filter1d(H[i,:m_,a],1.0,mode='nearest')) for a in range(3)],-1)
q0=Vb[j]; LS=[]
for dx,up_,r_ in((-.95,-.10,.95),(.98,-.05,.80),(-1.75,.25,.62),(1.70,.32,.70),(.15,.55,.55),(-.45,.75,.42)):
    w_=q0+sd*dx+O*(-.35-.25*abs(dx)*.3); d_,jj=T.query(w_); LS.append([*(w_*[1,1,0]),0,g.integers(0,18),r_,g.uniform(0,6.283),g.normal(0,.3),g.normal(0,.3)]); LS[-1][:3]=(w_[0],w_[1],max(Vb[jj][2],q0[2]-.4)+up_-.15*r_)
out['stones']=np.concatenate([out['stones'],np.array([[a_[0],a_[1],a_[2],*a_[4:]] if len(a_)==9 else a_ for a_ in LS],np.float32)]).astype(np.float32); out['lip']=np.r_[q0,O,sd].astype(np.float32)
F_=C[L>20]; lonely=np.zeros(len(F_),bool)
for k_ in range(8,74,6): cnt=np.array([len(z_) for z_ in cKDTree(F_[:,k_]).query_ball_point(F_[:,k_],.34)]); lonely|=cnt<6                 # single threads look like hair
out['fall']=F_[~lonely]; F_=out['fall']; print('fall strands',len(F_),'length',np.percentile(np.linalg.norm(np.diff(F_,axis=1),axis=2).sum(1),[5,50,95]).round(1),'end',F_[:,-1].mean(0).round(1),'spread mid',F_[:,40].std(0).round(2),'end z',np.percentile(F_[:,-1,2]-RZ,[5,50,95]).round(1),round(time.time()-t0,1)); np.savez(G+'water.npz',**out)
