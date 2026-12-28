"""the cave between metre 252.4 and 300.4: one broken surface around both tracks, taken from a field of distances, so that walls, roof, end wall and pillar are one piece of rock.
Everything is given in the frame MC (metres, plumb); the end wall and the gate are described in the frame MG of the gate: x to the right, y into the mountain, z up"""
from st_siding_base import *
VOX,CAP=.056,-.02; GC=inv(MC,MG)                                                                # GC: the gate seen from the cave
def section(u): a=aside(u); return a,-a/2,HW+a/2,HW+1.62*(np.maximum(a,0)/6.95)**.85      # offset of the siding, middle, half width and rise of the arch
# ---- outline of the gate as one sees it from the main line: left and top are the broken edge of a ledge in front of it, right is a crack
def zig(seed,a,b,lo,hi,amp):
    g=np.random.default_rng(seed); t=[a]
    while t[-1]<b: t.append(t[-1]+g.uniform(lo,hi))
    t=np.array(t); y=g.uniform(-1,1,len(t))*amp; T=np.sort(np.r_[t,t[1:-1]+.012]); Y=np.interp(T,t,y); j=np.searchsorted(t,T-.006); Y=Y+np.where(np.arange(len(T))%2,.35*amp,-.35*amp)*(g.random(len(T))<.5); return T,Y
_XL,_ZT,_XR=zig(5,-1.2,6.4,.18,.70,.115),zig(6,-3.6,3.6,.18,.75,.085),zig(9,-1.2,6.4,.14,.50,.052)
xl=lambda z:-2.35+np.interp(z,*_XL); zt=lambda x:5.27+np.interp(x,*_ZT); xr=lambda z:2.59+np.interp(z,*_XR)
def face(x,z,gate=True):
    """broken face of the end wall around the gate: depth y behind the plane of the gate (never in front of it), cracks"""
    P=np.stack([x,0*x+3.1,z*1.],1); w=np.stack([fbm(x,z,scale=.7,oct=3,seed=k)*.12 for k in(61,62,63)],1); Q=P+w; a,c1,_=blocks(Q,1.15,411,.40,(1.2,1,.85)); b,c2,_=blocks(Q,.47,431,.55,(1.15,1,.9)); c,c3,_=blocks(Q,.18,451,.8)
    r=.135+a*.21+b*.095+c*.034+fbm(x,z,scale=2.3,oct=2,seed=47)*.10+fbm(x,z,scale=.085,oct=4,seed=48)*.014; m1,m2=ss(-.15,.25,fbm(x,z,scale=.55,oct=3,seed=52)),ss(.0,.3,fbm(x,z,scale=.30,oct=3,seed=53)); k=np.clip(ss(.55,1,c1)*(.30+.65*m1)+.75*ss(.6,1,c2)*m2+.10*c3*m2,0,1)      # only some of the cracks are open and dark
    if gate: e=np.minimum(x-xl(z),zt(x)-z); r=r*(.18+.82*ss(.0,.75,e))+.012; r=np.where(r<.05,.05*np.exp((r-.05)/.05),r); r=np.where(r<.17,r,.17+.11*(1-np.exp(-(r-.17)/.11)))      # near the ledge the gate comes to the front: only a thin step is left; the slab stays thick enough
    return r,k
def wall(x,z):
    """the end wall around the opening: the same face, but left and above the gate it is a ledge in front of it"""
    r,k=face(x,z,False); f=.10*blocks(np.stack([x,0*x,z],1),1.6,470,.4)[0]; g=face(x,z,True)[0]; r=np.where((x>2.0)&(z<5.6),g*(1-ss(0,1.2,x-3.2))+r*ss(0,1.2,x-3.2),r*1.15-.18+f)
    d=np.minimum(x+2.16,np.maximum(5.10-z,x-2.70)); b=-.055-.05*np.abs(fbm(x,z,scale=.35,oct=2,seed=49))+ss(0,.40,d)*.7; return np.where(r<b,r,b),k
def head(X):
    """distance in front of the end wall for points of the gate's frame, its cracks"""
    r,k=wall(X[:,0],X[:,2]); return X[:,1]-r,k
def field(u,n,h,G):
    """> 0: rock, < 0: air (metres). u,n,h beside the main line, G the same points seen from the gate. Also the nearness of a crack"""
    a,nm,hw,ri=section(u); big=np.clip(a/3.5,0,1)
    lo=h<ZS; x,z=(n-nm)/hw,np.maximum(h-ZS,0)/ri; q=np.hypot(x,z); gn,gh=x/hw,z/ri; m=np.hypot(gn,gh)+1e-6; pc=np.where(lo,np.abs(n-nm)-hw,np.maximum(q*(q-1)/m/np.maximum(q,1e-3),-3.)); cn,ch=np.where(lo,np.sign(n-nm),gn/m),np.where(lo,0,gh/m)
    t=np.hypot(n,h-ZS)+1e-9; pt=np.where(lo,np.abs(n)-HW,t-HW); tn,th=np.where(lo,np.sign(n),n/t),np.where(lo,0,(h-ZS)/t)
    F=np.full(len(u),-.8,np.float32); K=np.zeros(len(u),np.float32); near=(pc>-.05)&(pc<1.05); end=G[:,1]>-.75; r=np.zeros(len(u)); k=np.zeros(len(u)); F[pc>=1.05]=.4
    if near.any(): i=np.flatnonzero(near); r_,k_=broken(np.stack([n[i]-cn[i]*pc[i],u[i],h[i]-ch[i]*pc[i]],1),3,big[i]); e=ss(.25,1.3,u[i]-U0); r_=np.minimum(r_*e+.27*(1-e),.93); r[i]=r_; k[i]=k_*e
    Fc=pc-np.where(near,r,.5); kc=k
    if end.any():
        i=np.flatnonzero(end); hd,kh=head(G[i]); A,B_=Fc[i],hd; w=np.clip(.5+.5*(A-B_)/.16,0,1); s=B_+(A-B_)*w+.16*w*(1-w); kc=kc.copy(); kc[i]=np.where(A>B_,kc[i],kh); Fc[i]=s
        # the main tunnel goes on through the end wall and must end in the profile of the next piece
        j=i[(pt[i]>-.05)&(pt[i]<1.05)]; Ft=pt.copy(); kt=np.zeros(len(u))
        if len(j):
            d=U1-u[j]; e=ss(.0,.85,d); w_=np.where(h[j]<ZS,np.where(n[j]>0,h[j]-ZF,WT-(h[j]-ZF)),WV+HW*np.arctan2(h[j]-ZS,n[j])); W=np.linspace(0,WT,1601); r0,c0=rockface(0*W,W,3); r_,k_=broken(np.stack([n[j]-tn[j]*pt[j],u[j],h[j]-th[j]*pt[j]],1),3,0*d); q0,qk=np.interp(w_,W,r0),np.interp(w_,W,c0); Ft[j]=pt[j]-(r_*e+q0*(1-e)); kt[j]=k_*e+qk*(1-e)
        A,B_=Fc[i],Ft[i]; w=np.clip(.5-.5*(A-B_)/.09,0,1); s=B_+(A-B_)*w-.09*w*(1-w); kc[i]=np.where(A<B_,kc[i],kt[i]); Fc[i]=s
    return np.clip(Fc,-.8,.8).astype(np.float32),kc.astype(np.float32)
def volume(vox=VOX):
    """the field on a grid that follows the slope of the line, and the surface in it"""
    from skimage.measure import marching_cubes
    t0=time.time(); x=np.arange(-11.6,3.75,vox); y=np.arange(-23.95,24.95,vox); z=np.arange(-1.12,8.35,vox); X,Y=np.meshgrid(x,y,indexing='ij'); s=X.shape; f=X.size; P0=np.c_[X.ravel(),Y.ravel(),np.zeros(f)]
    v0=times(MC,P0); u,n,h=metre(v0); zr=RAIL.p(u)[:,2]                                 # height of the rails under every column, seen along the vertical
    for _ in range(3): v0[:,2]=zr; u,n,h=metre(v0); zr=RAIL.p(u)[:,2]
    zr=v0[:,2]; v1=v0+[0,0,1.]; u1,n1,h1=metre(v1); V=np.empty(s+(len(z),),np.float32)
    for k,q in enumerate(z): uu,nn,hh=u+(u1-u)*q,n+(n1-n)*q,h+(h1-h)*q; G=back(MG,v0+np.array([0,0,q])); V[:,:,k]=field(uu,nn,hh,G)[0].reshape(s)
    print('field',V.shape,round(time.time()-t0,1),'s',flush=True)
    p,f,_,_=marching_cubes(V,0.); f=f[:,::-1] if False else f; ij=p[:,:2]; from scipy.ndimage import map_coordinates; zz=map_coordinates((zr-MC[2,3]).reshape(s),ij.T,order=1); v=np.c_[x[0]+ij[:,0]*vox,y[0]+ij[:,1]*vox,zz+z[0]+p[:,2]*vox]; print('surface',len(v),len(f),round(time.time()-t0,1),'s',flush=True); return v,f.astype(np.int64)
def coords(v): V=times(MC,v); u,n,h=metre(V); return u,n,h,back(MG,V)
def smoke(u,n,h): a=aside(u); return np.clip(ss(2.0,5.6,h)*.80*(1-.55*ss(2.,6.,-n))+.14+.22*fbm(u*.6,n*.8,h*.8,scale=1.3,oct=3,seed=23),0,1)
def water(u,n,h,G):
    """where water comes out of the mountain: nearly everywhere, most of it around the gate, none on it"""
    b=.50+.95*fbm(u,n,h*.25,scale=1.7,oct=3,seed=27)+.25*ss(284,297,u); return np.clip(b,0,1)
def _blocks_text():
    import st_siding_base as b,inspect; return ''.join(inspect.getsource(b)[a:a+1900] for a in [inspect.getsource(b).index('def _blocks(')])
def beside(u,n,h):
    """the first part of field(): how far a point is beyond the side wall or the roof of the cave, without the end wall"""
    a,nm,hw,ri=section(u); big=np.clip(a/3.5,0,1); lo=h<ZS; x,z=(n-nm)/hw,np.maximum(h-ZS,0)/ri; q=np.hypot(x,z); gn,gh=x/hw,z/ri; m=np.hypot(gn,gh)+1e-6; pc=np.where(lo,np.abs(n-nm)-hw,np.maximum(q*(q-1)/m/np.maximum(q,1e-3),-3.)); cn,ch=np.where(lo,np.sign(n-nm),gn/m),np.where(lo,0,gh/m)
    r=np.minimum(broken(np.stack([n-cn*pc,u,h-ch*pc],1),3,big)[0],.93); return pc-r
def volume2(vox=VOX):
    """side wall and roof of the cave alone, near the gate, on the same grid as volume(): they run on through the plane of the end wall"""
    from skimage.measure import marching_cubes; from scipy.ndimage import map_coordinates
    x=np.arange(-11.6,3.75,vox); y=np.arange(-23.95,24.95,vox); z=np.arange(-1.12,8.35,vox); x=x[x<-3.3]; y=y[y>22.3]; X,Y=np.meshgrid(x,y,indexing='ij'); s=X.shape; f=X.size; v0=times(MC,np.c_[X.ravel(),Y.ravel(),np.zeros(f)]); u,n,h=metre(v0); zr=RAIL.p(u)[:,2]
    for _ in range(3): v0[:,2]=zr; u,n,h=metre(v0); zr=RAIL.p(u)[:,2]
    zr=v0[:,2]; u1,n1,h1=metre(v0+[0,0,1.]); V=np.empty(s+(len(z),),np.float32)
    for k,q in enumerate(z): V[:,:,k]=np.clip(beside(u+(u1-u)*q,n+(n1-n)*q,h+(h1-h)*q),-.8,.8).reshape(s)
    p,f,_,_=marching_cubes(V,0.); ij=p[:,:2]; zz=map_coordinates((zr-MC[2,3]).reshape(s),ij.T,order=1); v=np.c_[x[0]+ij[:,0]*vox,y[0]+ij[:,1]*vox,zz+z[0]+p[:,2]*vox]; return v,f.astype(np.int64)
def cave():
    """models of the cave: name -> (points, triangles, layers cr tone wet)"""
    return kept('cave',_cave,_cave,smoke,water,volume,field,head,wall,face,section,broken,blocks,_blocks_text(),zig,beside,volume2,grown,cut,thin,repr([_XL,_ZT,_XR,VOX,U0,U1]))
def _cave():
    t0=time.time(); v,f=kept('volume',volume,volume,field,head,wall,face,section,broken,blocks,_blocks_text(),zig,repr([_XL,_ZT,_XR,VOX,U0,U1])); n_=normals(v,f); u,n,h,G=coords(v); flip=(np.stack([-(n+aside(u)/2),0*n,-(h-2.)],1)*(n_@inv(RAIL.M(276.),MC)[:,:3].T)).sum(1).mean()<0
    if flip: f=f[:,::-1]
    K=np.zeros(len(v)); K[:]=field(u,n,h,G)[1]; L=np.stack([K,smoke(u,n,h),water(u,n,h,G)],1)
    keep=lambda g:cut(v_,f_,L_,g)[:3]; v_,f_,L_=v,f,L; c=lambda:coords(v_)
    u,n,h,G=c(); v_,f_,L_=keep(u-(U0-.12)); u,n,h,G=c(); v_,f_,L_=keep((U1-.09)-u); u,n,h,G=c(); v_,f_,L_=keep(h+1.05)
    u,n,h,G=c(); v_,f_,L_=keep(np.maximum(G[:,0]-3.25,-.6-G[:,1]))      # room for the finer wall around the gate; side wall and roof run on there alone (volume2), so that they cross it
    u,n,h,G=c(); g=G[:,0]-3.25; i=np.flatnonzero((g<.1)&(G[:,1]>-.6)); y=wall(np.clip(G[i,0],-3.2,3.35),np.maximum(G[i,2],-.98))[0]; near=ss(-.14,-.03,G[i,1]-y)*(1-ss(0,.1,g[i])); v_=v_.copy(); v_[i]+=(MG[:,1]@MC[:,:3])*(near*.085)[:,None]
    v2,f2=volume2(); m2=normals(v2,f2); u,n,h,G=coords(v2); f2=f2[:,::-1] if (np.stack([-(n+aside(u)/2),0*n,-(h-2.)],1)*(m2@inv(RAIL.M(276.),MC)[:,:3].T)).sum(1).mean()<0 else f2; L2=np.stack([broken(np.stack([n,u,h],1),3,np.clip(aside(u)/3.5,0,1))[1],smoke(u,n,h),water(u,n,h,G)],1)
    v2,f2,L2=cut(v2,f2,L2,h+1.05)[:3]; G=coords(v2)[3]; v2,f2,L2=cut(v2,f2,L2,np.minimum(3.40-G[:,0],G[:,1]+.6))[:3]; G=coords(v2)[3]; v2,f2,L2=cut(v2,f2,L2,CAP+.52*ss(2.62,2.74,G[:,0])-G[:,1])[:3]
    v,f,L=thin(v_,f_,L_,.0080); v2,f2,L2=thin(v2,f2,L2,.0080); v,f,L=join([(v,f,L),(v2,f2,L2)]); v,i=np.unique(np.round(v,5),axis=0,return_inverse=True); i=i.ravel(); L_=np.zeros((len(v),3)); L_[i]=L; L=L_; f=i[f]; f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]; f=grown(v,f); u,n,h,G=coords(v); print('cave thinned',len(v_),'->',len(v),'triangles',len(f),round(time.time()-t0,1),'s',flush=True)
    cu=u[f].mean(1); out={}; e=[0,263.5,275.5,287.5,999]
    for i,(a,b) in enumerate(zip(e[:-1],e[1:])): k=(cu>=a)&(cu<b); out['siding_cave_%d'%i]=tidy(v,f[k],L)
    return out
def around():
    """the end wall around the gate, 2.4 cm fine, in the frame of the gate: the wall with its opening, the broken edge of the ledge"""
    st=.024; x=np.arange(-3.94,3.38,st); z=np.arange(-1.0,7.72,st); X,Z=np.meshgrid(x,z,indexing='ij'); q,w=X.ravel(),Z.ravel(); y,k=wall(q,w); v=np.stack([q,y,w],1); f=gridf(len(x),len(z)); f=f if normals(v,f)[:,1].mean()<0 else f[:,::-1]; V=times(MG,v); u,n,h=metre(V); L=np.stack([k,smoke(u,n,h),water(u,n,h,v)],1)
    g=np.max([xl(w)-q,w-zt(q),q-xr(w)-.006],0); v,f,L,e=cut(v,f,L,np.minimum(g,.30-beside(u,n,h))); return v,f,L,e
def foot(st=.03):
    """a second skin of rock behind the pillar between the two tunnels (frame of the gate): the grid of the cave ends just there and leaves chinks at its foot"""
    x=np.arange(3.18,4.56,st); z=np.arange(-1.02,4.60,st); X,Z=np.meshgrid(x,z,indexing='ij'); q,w=X.ravel(),Z.ravel(); d,k=broken(np.stack([q,0*q,w],1),7,0*q,.8); y=.19+.22*np.clip(d-.30,-.25,.4)*(1+.9*ss(3.7,4.1,q))+1.9*np.maximum(q-3.86-.17*fbm(w,.3*q,0*w,scale=.6,oct=3,seed=95),0)**1.25      # the corner to the main tunnel is broken, no straight edge
   
    v=np.stack([q,y,w],1); f=gridf(len(x),len(z)); f=f if normals(v,f)[:,1].mean()<0 else f[:,::-1]; u,n,h=metre(times(MG,v)); return v,f,np.stack([k,smoke(u,n,h),water(u,n,h,v)],1)
def collar(end):
    """behind the joint between the cave and the pieces of the main tunnel a second skin a hand's breadth deeper (frame MC), so that no chink between them looks into nothing. end 1: at metre 300.3 only the right side, because left of it is the pillar"""
    w=np.linspace(0,WV+WA*.62 if end else WT,300 if end else 460); r0,c0=rockface(0*w,w,3); D=np.array([.44,.17,.07,.15,.42]); U=(300.31 if end else 252.31)+np.array([-.44,-.20,-.02,.16,.40]); O=[]
    for u,d in zip(U,D): o=HW+r0+d+.03*fbm(w,0*w+u,0*w,scale=.35,oct=3,seed=91); a=np.clip((w-WV)/HW,0,np.pi); n=o*np.cos(a); h=np.where(w<WV,ZF+w,np.where(w>WV+WA,ZF+WT-w,ZS+o*np.sin(a))); O.append(RAIL(np.full(len(w),u),n,h))
    V=np.concatenate(O); v=back(MC,V); f=gridf(len(U),len(w)); u,n,h=metre(V); i=np.stack([-n,0*n,ZS-1.-h],1); m=normals(v,f); f=f if (m*i).sum(1).mean()>0 else f[:,::-1]; return v,f,np.stack([np.tile(c0*.6+.2,len(U)),smoke(u,n,h),water(u,n,h,back(MG,V))],1)
def backs(v,f,L,G,near=.16):
    """the thin edge of rock in front of the open gate is seen from inside as well: its triangles once more, turned round. G: the points in the frame of the gate"""
    c=G[f].mean(1); g=np.max([xl(c[:,2])-c[:,0],c[:,2]-zt(c[:,0]),c[:,0]-xr(c[:,2])],0); k=(c[:,1]>-.50)&(c[:,1]<.4)&(g<near)&(c[:,2]>-.9); q=f[k][:,::-1]; u,i=np.unique(q,return_inverse=True); return np.concatenate([v,v[u]]),np.concatenate([f,i.reshape(-1,3)+len(v)]),np.concatenate([L,L[u]*[1,1,.6]])
def gate_face(st=.022):
    """the face of the gate in its frame: a little softer than rock, because it was made with a trowel"""
    from scipy.ndimage import gaussian_filter
    x=np.arange(-2.62,2.76,st); z=np.arange(.03,5.4301,st); X,Z=np.meshgrid(x,z,indexing='ij'); q,w=X.ravel(),Z.ravel(); y,k=face(q,w,True); b=-beside(*metre(times(MG,np.stack([q,0*q,w],1)))); e=.20+.80*ss(-.02,.70,b); y=.012+(y-.012)*e; P=np.stack([q,0*q+5.3,w],1)+np.stack([fbm(q,w,scale=.35,oct=2,seed=i)*.05 for i in(81,82,83)],1); y=gaussian_filter(y.reshape(X.shape),.62).ravel(); y=y+e*ss(.02,.45,xr(w)-q)*(.042*blocks(P,.34,471,.6,(1.2,1,.9))[0]+.017*blocks(P,.125,473,.8)[0])+fbm(q,w,scale=.10,oct=3,seed=71)*.007; y=np.where(y>.27,.27+.04*(1-np.exp(-(y-.27)/.04)),y); k=k*(.15+.85*ss(-.12,.22,fbm(q,w,scale=.42,oct=3,seed=74)));      # smaller facets on the big blocks, and the painted cracks run out here and there
    v=np.stack([q,np.maximum(y,.004),w],1); f=gridf(len(x),len(z)); f=f if normals(v,f)[:,1].mean()<0 else f[:,::-1]; L=np.stack([k,np.clip(.25+.5*fbm(q,w,scale=1.6,oct=3,seed=72),0,1)],1); v,f,L,e=cut(v,f,L,xr(w)-.003-q); return v,f,L,e
if __name__=='__main__':
    C=cave(); [print(k,len(v),len(f),v.min(0).round(2),v.max(0).round(2),L.min(0).round(2),L.max(0).round(2)) for k,(v,f,L) in C.items()]; a=around(); print('around',len(a[0]),len(a[1]),a[0].min(0).round(2),a[0].max(0).round(2)); g=gate_face(); print('gate',len(g[0]),len(g[1]),g[0].min(0).round(3),g[0].max(0).round(3))
    import pickle; pickle.dump((C,a,g),open(WORK+'rock.pkl','wb'),4)
